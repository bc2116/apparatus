"""Capture only the non-sensitive evidence of a blocked manual rehearsal."""
from datetime import datetime, timedelta
from pathlib import Path
import argparse
import io
import json
import re
import zipfile

from capture import ASSEMBLE, FLAT, INPUTS, MAC, PROOFS, REQUIRED, SIGNED, SKIP, UNSIGNED, WIN
from capture import fetch, members, save
from observe import RC, WORKFLOW, api, check, sha
from signatures import output, runner, select
from timestamp import inspect_timestamp

ID = 53067617254
CANDIDATE = "7dac2245ce769739a68605e242c6a2eb4b429655"
EXE = "apparatus-installer.exe"
PKG = "apparatus-installer.pkg"
ARCHIVES = {INPUTS, SIGNED[EXE], *UNSIGNED.values()}


def check_jobs(run):
    check(run["id"] == ID and run["head_sha"] == CANDIDATE and run["run_attempt"] == 1, "first attempt")
    check(run["path"] == WORKFLOW and run["event"] == "workflow_dispatch" and
          run["head_branch"] == "main", "manual main")
    check(run["conclusion"] == "failure" and run["status"] == "completed", "unexpected result")
    jobs = {j["name"]: j for j in run["jobs"]}
    check(len(jobs) == len(run["jobs"]) and SKIP | REQUIRED <= jobs.keys(), "jobs")
    check({k for k, j in jobs.items() if j["conclusion"] == "success"} == REQUIRED - {MAC, ASSEMBLE},
          "build and Windows jobs")
    check({k for k, j in jobs.items() if j["conclusion"] == "failure"} == {MAC}, "failure scope")
    check(all(j["conclusion"] == "skipped" for k, j in jobs.items() if k not in REQUIRED - {ASSEMBLE}),
          "assembly, acceptance or publication")
    check(any(k.startswith("Native install and repair") for k in jobs), "native acceptance")
    check(jobs[MAC]["id"] == 164327540529, "failed job identity")
    for name, expected in PROOFS.items():
        steps = {s["name"]: s["conclusion"] for s in jobs[name]["steps"]}
        if name == ASSEMBLE:
            continue
        if name == MAC:
            check([steps.get(key) for key in expected] == ["failure", "skipped", "skipped"], "Mac steps")
        else:
            check(all(steps.get(key) == "success" for key in expected), name)
    return jobs


def check_time(job, local):
    step, = [s for s in job["steps"] if s["name"] == "Sign the downloaded Windows installer"]
    stamp = datetime.fromisoformat(local["timestamp_utc"])
    start, end = [datetime.fromisoformat(step[k].replace("Z", "+00:00")) for k in ("started_at", "completed_at")]
    check(start <= stamp < end + timedelta(seconds=1), "executable timestamp outside signing step")
    check(local["sha256_imprint"] == local["signature_sha256"], "signature timestamp mismatch")


def capture(directory, downloads):
    check(not directory.exists() and not downloads.exists(), "fresh output required")
    for p in (directory, downloads):
        check(Path.cwd() not in p.resolve().parents, "use an external evidence directory")
    root = f"actions/runs/{ID}"
    base = root + "/attempts/1"
    run = api(base, "{id,run_attempt,workflow_id,event,head_branch,head_sha,created_at,updated_at,"
              "status,conclusion,path,html_url}")
    run["jobs"] = api(base + "/jobs?per_page=100",
                      "[.jobs[]|{id,name,started_at,completed_at,html_url,status,conclusion,steps}]")
    jobs = check_jobs(run)
    run["workflow_sha256"] = sha(Path(WORKFLOW).read_bytes())
    run["approvals"] = api(root + "/approvals", "[.[]|{state,environments:[.environments[].name]}]")
    check(run["approvals"] and all(r["state"] == "approved" and set(r["environments"]) == {"signing"}
                                   for r in run["approvals"]), "approval scope")
    catalog = api(root + "/artifacts?per_page=100")["artifacts"]
    check(len(catalog) == 4 and {a["name"] for a in catalog} == ARCHIVES, "unexpected artifacts")
    saved, files = {}, {}
    downloads.mkdir()
    for item in catalog:
        name = item["name"]
        check(not item["expired"] and item["workflow_run"]["head_sha"] == CANDIDATE and
              item["workflow_run"]["id"] == ID, "artifact origin")
        data = fetch(f"actions/artifacts/{item['id']}/zip")
        check("sha256:" + sha(data) == item["digest"], "archive hash")
        (downloads / (name + ".zip")).write_bytes(data)
        files[name] = members(data)
        saved[name] = {k: item[k] for k in ("id", "digest", "created_at", "expires_at", "size_in_bytes")}
        saved[name].update(members={k: sha(v) for k, v in files[name].items()},
                           run_id=ID, head_sha=CANDIDATE, download_digest_verified=True)
    pkg = json.loads((RC / "package-equivalence.json").read_text())
    expected = {**pkg["artifacts"], **{k: sha(Path(p).read_bytes()) for k, p in FLAT.items()}}
    section = Path("CHANGELOG.md").read_text().split("## v0.0.4\n", 1)[1].split("\n## ", 1)[0].strip()
    notes = ("# Dry-run release — not published to PyPI\n\n## v0.0.4\n\n" + section + "\n").encode()
    expected["release-notes.md"] = sha(notes)
    check(len(files[INPUTS]) == 6 and {Path(k).name: sha(v) for k, v in files[INPUTS].items()}
          == expected, "build input parity")
    for name, asset in [(EXE, SIGNED[EXE]), *UNSIGNED.items()]:
        check(set(files[asset]) == {name}, "single installer per upload")
    check(files[SIGNED[EXE]][EXE] != files[UNSIGNED[EXE]][EXE], "Windows unsigned replacement")
    exe = downloads / EXE
    exe.write_bytes(files[SIGNED[EXE]][EXE])
    stamp = inspect_timestamp(exe, saved[SIGNED[EXE]]["members"][EXE])
    check_time(jobs[WIN], stamp)
    with zipfile.ZipFile(io.BytesIO(fetch(base + "/logs"))) as logs:
        windows = output(logs, run, WIN, "Verify Azure-signed Windows installer")
        check(any(re.search(r"Successfully verified: .*apparatus-installer\.exe$", line)
                  for line in windows), "signtool")
        images = {n: runner(logs, run, n) for n in REQUIRED - {ASSEMBLE}}
        compiler = select(output(logs, run, "Build Windows installer wrapper", "Install pinned Inno Setup"),
                          r"Inno Setup 7 \(\d+-bit\) Command-Line Compiler")
        build = select(output(logs, run, "Build macOS installer wrapper", "Build and verify macOS installer"),
                       r"(?:ProductName|ProductVersion|BuildVersion):\s*[\w.]+|[a-f0-9]{64}\s+/usr/bin/(?:pkgbuild|productbuild)")
        check(compiler and all(any(v.endswith("/" + t) for v in build)
                               for t in ["pkgbuild", "productbuild"]), "compiler evidence")
    # Read the known failure in memory. Keep only predetermined classifications.
    log = fetch(f"actions/jobs/{jobs[MAC]['id']}/logs").decode("utf-8", errors="replace")
    check("productsign: Wrote signed product" in log, "product signing result")
    check(any("403" in row and "a required agreement is missing or has expired" in row.lower()
              for row in log.splitlines()), "expected Apple agreement failure")
    check("status: Accepted" not in log and "The staple and validate action worked!" not in log,
          "unexpected ticket")
    data = {"observations": {"windows_signtool_success": True, "mac_productsign_wrote_package": True,
            "apple_http_status": 403, "agreement": "missing or expired",
            "notarization_confirmed": False, "staple_confirmed": False, "signed_mac_upload": False,
            "final_archive": False}, "runner_images": images, "compiler": compiler, "mac_build": build}
    directory.mkdir()
    for name, record in [("attempt-1.json", run), ("archives-1.json", saved),
                         ("observations-1.json", data), ("windows-timestamp-1.json", stamp)]:
        save(directory, name, record)
    print("Verified four downloads, six inputs, Windows signature and timestamp, Apple agreement failure")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--downloads", type=Path, required=True)
    options = parser.parse_args()
    capture(options.output, options.downloads)
