"""Capture one manual signing run without executing either installer."""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import zipfile

from observe import RC, REPO, VERSION, WORKFLOW, api, check, sha

WIN = "Sign Windows installer with Azure Artifact Signing"
MAC = "Sign and notarize macOS installer"
ASSEMBLE = "Assemble release files and checksums"
REQUIRED = {"Build release files", "Build Windows installer wrapper",
            "Build macOS installer wrapper", WIN, MAC, ASSEMBLE}
SKIP = {"Sign Windows installer", "Publish apparatus-core to PyPI",
        "Create GitHub Release", "Validate published acceptance source"}
PROOFS = {
    "Build release files": ["Check release version and mode", "Build universal payload",
                            "Build apparatus-core distribution", "Upload release files"],
    "Build Windows installer wrapper": ["Install pinned Inno Setup", "Upload unsigned Windows installer"],
    "Build macOS installer wrapper": ["Build and verify macOS installer", "Upload unsigned macOS installer"],
    WIN: ["Verify Azure signing input", "Sign the downloaded Windows installer", "Verify Azure-signed Windows installer",
          "Exercise Azure-signed Windows installer dry-run", "Upload Azure-signed Windows installer"],
    MAC: ["Sign, notarize, and staple installer package", "Re-verify signed macOS package payload",
          "Upload signed macOS installer package"],
    ASSEMBLE: ["Install Azure-signed Windows installer", "Install signed macOS installer package",
               "Generate SHA256SUMS", "Upload final release files"],
}
FINAL = "apparatus-release-" + VERSION
INPUTS = "apparatus-release-inputs-" + VERSION
SIGNED = {
    "apparatus-installer.exe": "apparatus-azure-signed-windows-installer-" + VERSION,
    "apparatus-installer.pkg": "apparatus-signed-macos-installer-" + VERSION,
}
UNSIGNED = {
    "apparatus-installer.exe": "apparatus-unsigned-windows-installer-" + VERSION,
    "apparatus-installer.pkg": "apparatus-unsigned-macos-installer-" + VERSION,
}
FLAT = {"bootstrap-apparatus.sh": "installer/macos/bootstrap-apparatus.sh",
        "bootstrap-apparatus.ps1": "installer/windows/bootstrap-apparatus.ps1"}


def fetch(path):
    return subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"], timeout=180)


def members(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        check(len(set(names)) == len(names), "duplicate member")
        check(sum(item.file_size for item in archive.infolist()) < 200_000_000, "unexpected size")
        for item in archive.infolist():
            check(not (stat.S_ISLNK(item.external_attr >> 16) or "\\" in item.filename or
                       item.filename.startswith("/") or ".." in Path(item.filename).parts),
                  "unexpected path")
        return {name: archive.read(name) for name in names if not name.endswith("/")}


def save(root, name, data):
    path = root / name
    check(not path.exists(), "use a fresh capture directory")
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def verify_jobs(run, jobs, candidate):
    check(run["event"] == "workflow_dispatch" and run["head_branch"] == "main", "manual main run")
    check(run["head_sha"] == candidate and run["path"] == WORKFLOW, "candidate source")
    check(run["status"] == "completed" and run["conclusion"] == "success", "workflow status")
    check(len(jobs) == len({j["name"] for j in jobs}), "duplicate job")
    outcomes = {j["name"]: j["conclusion"] for j in jobs}
    check({n for n, v in outcomes.items() if v == "success"} == REQUIRED, "selected build and signing jobs")
    check(all(outcomes.get(name) == "skipped" for name in SKIP), "nonselected and publication jobs")
    check(any(name.startswith("Native install and repair") and result == "skipped"
              for name, result in outcomes.items()), "native acceptance must be skipped")
    check(all(j["conclusion"] == "skipped" for j in jobs if j["name"] not in REQUIRED), "unexpected job")
    for job in jobs:
        steps = {s["name"]: s["conclusion"] for s in job["steps"]}
        for name in PROOFS.get(job["name"], ()):
            check(steps.get(name) == "success", name)


def verify_files(contents, candidate):
    final = contents[FINAL]
    expected = set(candidate["artifacts"]) | set(FLAT) | set(SIGNED)
    check(len(expected) == 7 and set(final) == expected | {"release-notes.md", "SHA256SUMS"}, "release set")
    lines = final["SHA256SUMS"].decode().splitlines()
    check(len(lines) == 7 and all(re.fullmatch(r"[0-9a-f]{64} [ *][\w.-]+", line) for line in lines),
          "checksum format")
    sums = {line[66:]: line[:64] for line in lines}
    check(set(sums) == expected, "checksum names")
    check(all(sha(final[p]) == v for p, v in sums.items()), "final checksums")
    for key, name in SIGNED.items():
        check(contents[name] == {key: final[key]}, "signed installer provenance")
        check(set(contents[UNSIGNED[key]]) == {key} and contents[UNSIGNED[key]][key] != final[key],
              "unsigned replacement")
    for key, src in FLAT.items():
        check(final[key] == Path(src).read_bytes(), "frozen bootstrap")
    source = contents[INPUTS]
    mapped = {Path(k).name: value for k, value in source.items()}
    check(len(mapped) == len(source) == 6, "release input count")
    check(mapped == {k: final[k] for k in (expected - set(SIGNED)) | {"release-notes.md"}},
          "build to assembly parity")
    notes = Path("CHANGELOG.md").read_text(encoding="utf-8")
    heading = "## v" + VERSION
    body = notes.split(heading + "\n", 1)[1].split("\n## ", 1)[0].strip()
    check(final["release-notes.md"].decode() == "# Dry-run release — not published to PyPI\n\n"
          + heading + "\n\n" + body + "\n", "dry-run release notes")
    wheel, = [name for name in final if name.endswith(".whl")]
    actual = {key: sha(data) for key, data in members(final[wheel]).items()}
    check(actual == candidate["member_hashes"], "wheel members")
    sdist, = [name for name in final if name.endswith(".tar.gz")]
    with tarfile.open(fileobj=io.BytesIO(final[sdist]), mode="r:gz") as tar:
        rows = tar.getmembers()
        prefix = f"apparatus_core-{VERSION}/"
        check(all(m.isfile() and m.name.startswith(prefix) for m in rows), "source archive layout")
        actual = {m.name.removeprefix(prefix): sha(tar.extractfile(m).read()) for m in rows}
        check(len(actual) == len(rows) and actual == candidate["sdist_members"], "source archive members")
    check(all(sums[k] == v for k, v in candidate["artifacts"].items()), "candidate artifact hashes")
    return sums


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--downloads", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    check(not args.output.exists() and not args.downloads.exists(), "fresh paths required")
    check(all(Path.cwd() not in p.resolve().parents for p in [args.output, args.downloads]), "external paths")
    pre = json.loads(args.before.read_text())
    candidate = pre["source"]["candidate"]
    base = f"actions/runs/{args.run}"
    raw = api(base)
    attempt = raw["run_attempt"]
    check(attempt > 1, "expected a Mac signing retry")
    jobs = api(base + f"/attempts/{attempt}/jobs?per_page=100")["jobs"]
    check(all(j["run_attempt"] == attempt and j["head_sha"] == candidate for j in jobs), "job origin")
    verify_jobs(raw, jobs, candidate)
    check(raw["id"] == args.run and raw["workflow_id"] == pre["source"]["workflow"]["id"], "run identity")
    receipt = {k: raw[k] for k in (
        "id", "run_attempt", "event", "head_sha", "head_branch", "status", "conclusion",
        "created_at", "run_started_at", "updated_at", "html_url", "path", "workflow_id",
    )}
    receipt["workflow_sha256"] = sha(Path(WORKFLOW).read_bytes())
    check(receipt["workflow_sha256"] == pre["source"]["workflow_sha256"], "workflow drift")
    receipt["jobs"] = [{k: j[k] for k in (
        "id", "name", "status", "conclusion", "started_at", "completed_at", "html_url", "steps",
    )} for j in jobs]
    approvals = api(base + "/approvals", "[.[] | {state,environments:[.environments[].name]}]")
    check(approvals and all(row["state"] == "approved" and set(row["environments"]) == {"signing"}
                            for row in approvals), "only signing approved")
    receipt["approvals"] = approvals
    check(api(base, ".run_attempt") == attempt, "attempt changed during capture")
    args.downloads.mkdir(parents=True)
    args.output.mkdir(parents=True)
    save(args.output, "run.json", receipt)
    catalog = api(base + "/artifacts?per_page=100")["artifacts"]
    selected = {FINAL, INPUTS, *SIGNED.values(), *UNSIGNED.values()}
    check(len(catalog) == len(selected) and {a["name"] for a in catalog} == selected, "artifact set")
    records, contents = {}, {}
    for a in catalog:
        name = a["name"]
        origin = a["workflow_run"]
        check(not a["expired"] and origin["head_sha"] == candidate and origin["id"] == args.run,
              "artifact origin")
        data = fetch(f"actions/artifacts/{a['id']}/zip")
        check("sha256:" + sha(data) == a["digest"], name + " archive digest")
        (args.downloads / (name + ".zip")).write_bytes(data)
        contents[name] = members(data)
        records[name] = {key: a[key] for key in ("id", "digest", "created_at", "expires_at", "size_in_bytes")}
        records[name]["run_id"] = origin["id"]
        records[name]["head_sha"] = origin["head_sha"]
        records[name]["download_digest_verified"] = True
        records[name]["members"] = {p: sha(b) for p, b in contents[name].items()}
    save(args.output, "artifacts.json", records)
    pkg = json.loads((RC / "package-equivalence.json").read_text())
    totals = verify_files(contents, pkg)
    for name in ("SHA256SUMS", "release-notes.md"):
        (args.output / name).write_bytes(contents[FINAL][name])
    for name in totals:
        (args.downloads / name).write_bytes(contents[FINAL][name])
    save(args.output, "verification.json", {
        "distributables": totals, "verified_downloads": len(contents),
        "wheel_members": len(pkg["member_hashes"]), "sdist_members": len(pkg["sdist_members"]),
        "exact_candidate_artifacts": True, "assembly_matches_signed_uploads": True,
        "unsigned_replaced": True, "notes_match": True,
    })
    print("Verified six archives, both signing uploads, all seven files and notes")


if __name__ == "__main__":
    main()
