"""Retain only allowlisted build and signing evidence. Never execute an installer."""
import argparse
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

from capture import WIN, MAC, ASSEMBLE, REQUIRED, fetch, save
from observe import WORKFLOW, check, sha
from timestamp import inspect_timestamp


def output(logs, run, job, step):
    record, = [j for j in run["jobs"] if j["name"] == job]
    interval, = [s for s in record["steps"] if s["name"] == step]
    check(interval["conclusion"] == "success", "unsuccessful step " + step)
    prefix = re.escape(job) + r"/[0-9]+_" + re.escape(step) + r"\.txt"
    matches = [name for name in logs.namelist() if re.fullmatch(prefix, name)]
    combined = not matches
    if combined:
        # GitHub also serves combined, timestamped text per job. Restrict
        # observations to the seconds covered by the corresponding step.
        pattern = r"[0-9]+_" + re.escape(job) + r"\.txt"
        matches = [name for name in logs.namelist() if re.fullmatch(pattern, name)]
    check(len(matches) == 1, "missing log step " + step)
    echo = False
    for row in logs.read(matches[0]).decode("utf-8", errors="replace").splitlines():
        stamp = row[:19]
        row = re.sub(r"^\d{4}-\d\d-\d\dT\S+\s*", "", row)
        row = re.sub(r"\x1b\[[0-9;]*m", "", row).strip()
        if "##[group]Run " in row:
            echo = True
        if echo:
            if "##[endgroup]" in row:
                echo = False
            continue
        if not combined or (re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", stamp) and
                            interval["started_at"][:19] <= stamp <= interval["completed_at"][:19]):
            yield row


def select(lines, pattern):
    return [s for s in lines if re.fullmatch(pattern, s)]


def runner(logs, run, name):
    image = False
    values = []
    for line in output(logs, run, name, "Set up job"):
        if line == "##[group]Runner Image":
            image = True
        elif line == "##[endgroup]":
            image = False
        elif image and re.fullmatch(r"(Image|Version): [\w.-]+", line):
            values.append(line)
    check(any(v.startswith("Image: ") for v in values), "runner image for " + name)
    return values


def hosted(first, retry, run):
    # A failed-job retry carries forward the completed builds and Windows signer.
    # Read each log from the attempt that actually ran that job.
    attempts = {job: run["run_attempt"] if job == MAC else 1 for job in REQUIRED - {ASSEMBLE}}
    images = {job: runner(retry if job == MAC else first, run, job) for job in attempts}
    compiler = select(output(first, run, "Build Windows installer wrapper", "Install pinned Inno Setup"),
                      r"Inno Setup 7 \(\d+-bit\) Command-Line Compiler")
    check(compiler, "Inno Setup banner")
    mac_info = select(output(first, run, "Build macOS installer wrapper", "Build and verify macOS installer"),
                      r"(?:ProductName|ProductVersion|BuildVersion):\s*[\w.]+|[a-f0-9]{64}\s+/usr/bin/(?:pkgbuild|productbuild)")
    for tool in ("pkgbuild", "productbuild"):
        check(any(row.endswith("/" + tool) for row in mac_info), "Mac build tool " + tool)
    verified = any(re.search(r"Successfully verified: .*apparatus-installer\.exe$", row)
                   for row in output(first, run, WIN, "Verify Azure-signed Windows installer"))
    check(verified, "Windows verifier output")
    mac = list(output(retry, run, MAC, "Sign, notarize, and staple installer package"))
    observations = [
        "status: Accepted", "The staple and validate action worked!",
        "Status: signed by a developer certificate issued by Apple for distribution",
        "source=Notarized Developer ID", "The validate action worked!",
    ]
    for marker in observations:
        check(any(marker in line for line in mac), marker)
    payload = "macOS package payload and launcher verified."
    check(payload in output(retry, run, MAC, "Re-verify signed macOS package payload"), "post-sign payload")
    workflow = Path(WORKFLOW).read_text()
    check(sha(workflow.encode()) == run["workflow_sha256"], "unexpected release workflow")
    inno = re.search(r"INNO_SETUP_VERSION: '([\d.]+)'\s+INNO_SETUP_SHA256: ([0-9a-f]{64})", workflow)
    check(inno, "pinned compiler")
    for marker in ("verify /pa /tw", "Get-AuthenticodeSignature", "TimeStamperCertificate",
                   "Embedded bootstrap SHA-256 verified", "timestamp-rfc3161:", "timestamp-digest: SHA256"):
        check(marker in workflow, "missing Windows check")
    return {"run": run["id"], "attempt": run["run_attempt"], "runner_images": images, "log_attempts": attempts,
            "windows": {"compiler": compiler, "pinned": inno[1], "expected_sha256": inno[2],
                        "signtool_verified": True, "timestamp": "RFC 3161 SHA256",
                        "basis": "Verified Azure signature and dry-run steps on the recorded workflow revision"},
            "macos": {"build_tools": mac_info, "signing_output": observations, "payload_output": payload},
            "limitations": "Individual signtool, productsign, notarytool and stapler versions were not emitted"}


def local(pkg, expected):
    check(pkg.name == "apparatus-installer.pkg" and not pkg.is_symlink() and sha(pkg.read_bytes()) == expected,
          "local package identity")
    results = {}
    for label, command, pattern in [
        ("package_signature", ["pkgutil", "--check-signature", pkg], "Status: signed by a developer certificate issued by Apple for distribution"),
        ("gatekeeper", ["spctl", "--assess", "--type", "install", "--verbose=2", pkg], "source=Notarized Developer ID"),
        ("staple", ["xcrun", "stapler", "validate", pkg], "The validate action worked!"),
        ("payload", ["installer/macos/verify-package.sh", pkg], "macOS package payload and launcher verified."),
    ]:
        p = subprocess.run(command, text=True, capture_output=True, timeout=150)
        combined = p.stdout + p.stderr
        matched = pattern in combined
        if label == "package_signature":
            matched = matched and bool(re.search(r"(?m)^\s*\d+\.\s+Developer ID Installer: [^\r\n]+$", combined))
        results[label] = {"exit": p.returncode, "expected_output_present": matched,
                          "output_sha256": sha(combined.encode())}
    check(sha(pkg.read_bytes()) == expected, "Mac package was modified")
    return {"package_sha256": expected, "observations": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--package", type=Path, required=True)
    args = p.parse_args()
    run = json.loads((args.output / "run.json").read_text())
    totals = json.loads((args.output / "verification.json").read_text())["distributables"]
    base = f"actions/runs/{run['id']}/attempts"
    check(run["run_attempt"] > 1, "expected a Mac signing retry")
    with (zipfile.ZipFile(io.BytesIO(fetch(base + "/1/logs"))) as first,
          zipfile.ZipFile(io.BytesIO(fetch(base + f"/{run['run_attempt']}/logs"))) as retry):
        verified = hosted(first, retry, run)
    save(args.output, "signatures.json", verified)
    windows = inspect_timestamp(args.package.with_suffix(".exe"), totals["apparatus-installer.exe"])
    save(args.output, "local-windows-timestamp.json", windows)
    observed = local(args.package, totals["apparatus-installer.pkg"])
    save(args.output, "local-macos.json", observed)
    check(all(v["exit"] == 0 and v["expected_output_present"] for v in observed["observations"].values()),
          "inspect local verification results")
    print("Verified hosted signers, embedded Windows timestamp and local macOS package without installation")


if __name__ == "__main__":
    main()
