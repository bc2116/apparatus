"""Check the release rehearsal records in a candidate checkout, offline."""
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
import subprocess
import sys

from retry import compare_carried_jobs, instant, verify_failures
from capture import ASSEMBLE, MAC, REQUIRED, FINAL, FLAT, INPUTS, SIGNED, UNSIGNED, WIN, verify_jobs
from observe import EXPECTED, RC, WORKFLOW, check, sha

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text())


def verify_recovery(pre, post, run, artifacts, sig, stamp):
    attempt = run["run_attempt"]
    check(attempt == 3, "signed attempt number")
    first, seen, previous = verify_failures(read, pre, attempt - 1)
    jobs = {job["name"]: job for job in run["jobs"]}
    check(set(jobs) == set(first) and jobs[MAC]["id"] not in seen, "retry scope")
    compare_carried_jobs(first, jobs)
    check(run["created_at"] == read("attempt-1.json")["created_at"], "workflow start")
    check(previous <= instant(run["run_started_at"]) <= instant(jobs[MAC]["started_at"])
          <= instant(jobs[MAC]["completed_at"]) <= instant(jobs[ASSEMBLE]["started_at"])
          <= instant(jobs[ASSEMBLE]["completed_at"]) <= instant(run["updated_at"])
          <= instant(post["observed"]), "recovery timeline")
    check(run["approvals"] == [{"state": "approved", "environments": ["signing"]}], "retry approval")
    for name, entry in read("archives-1.json").items():
        check(artifacts[name] == entry, "changed archive " + name)
    for name in (SIGNED["apparatus-installer.pkg"], FINAL):
        check(instant(run["run_started_at"]) <= instant(artifacts[name]["created_at"])
              <= instant(run["updated_at"]), "fresh archive " + name)
    check(stamp == read("windows-timestamp-1.json"), "Windows timestamp changed")
    original = read("observations-1.json")
    check(original["mac_build"] == sig["macos"]["build_tools"] and
          original["compiler"] == sig["windows"]["compiler"], "build evidence")
    expected = {job: attempt if job == MAC else 1 for job in REQUIRED - {ASSEMBLE}}
    check(sig["log_attempts"] == expected and set(sig["runner_images"]) == set(expected), "log origin")
    for job, number in expected.items():
        if number == 1:
            check(original["runner_images"][job] == sig["runner_images"][job], "original runner")
    print("Verified", len(seen), "superseded Mac jobs and signed attempt", attempt)


def verify():
    actual = {p.name: sha(p.read_bytes()) for p in HERE.iterdir()
              if p.is_file() and p.name != "manifest.json"}
    check(actual == read("manifest.json"), "manifest")
    check(not any(p.is_symlink() for p in HERE.iterdir()), "unexpected link")
    pre, post = read("before.json"), read("after.json")
    run, capture = read("run.json"), read("verification.json")
    for key in ("inventory", "source", "controls"):
        check(pre[key] == post[key], "changed " + key)
    inventory, controls = pre["inventory"], pre["controls"]
    check(controls["configuration"] == EXPECTED and controls["publish_mode"] == "unset", "signing mode")
    check(any(r["reviewers"] for r in controls["signing"]["approvals"]), "reviewer")
    check({"type": "branch", "name": "main"} in controls["signing"]["branches"], "main policy")
    check(inventory["current"] == "0.0.3" and "0.0.4" not in inventory["pypi"], "PyPI hold")
    check(not any(t["name"] == "v0.0.4" for t in inventory["tags"]), "tag hold")
    check(not any(t["tag"] == "v0.0.4" for t in inventory["releases"]), "release hold")
    source = pre["source"]
    check(source["candidate"] == "7dac2245ce769739a68605e242c6a2eb4b429655" and run["id"] == 53067617254, "pinned run")
    check(source["ci"]["head_sha"] == source["candidate"] and source["ci"]["conclusion"] == "success", "candidate CI")
    merged = read("candidate-merge.json")
    pr = merged["merge"]
    check(pr["number"] == 86 and pr["state"] == "MERGED" and pr["mergeCommit"]["oid"] == source["candidate"],
          "candidate PR")
    check(pr["headRefOid"] == "8f646a71b4438ae698c0559751eeeb0546e0ba51" and pr["baseRefOid"] == "648741ec880481dc1a7c0a66c597a68c83fe8268", "reviewed commits")
    check(len(pr["checks"]) == 11 and all(v == "SUCCESS" for _, v in pr["checks"]), "candidate PR checks")
    check(merged["tree"] == source["tree"] and merged["build_input"] == source["tested"], "merge identity")
    check(merged["source_inputs"] + merged["release_inputs"] == source["release_input_count"] and
          merged["source_inputs"] == source["core_input_count"], "candidate inputs")
    check(source["docs_only_after_tested_revision"] and merged["documentation_changes"] == 29, "candidate drift")
    check(merged["no_save"]["entries"] > 0 and merged["no_save"]["unchanged_after_refusal"] and
          merged["no_save"]["requested_note_only"], "repeated no-save check")
    commands = json.loads((RC / "commands.json").read_text())
    check(merged["readiness"] == {r["label"]: r["return_code"] for r in commands}, "merged readiness checks")
    extended = json.loads((RC / "extended.json").read_text())
    check(merged["extended"] == {r["label"]: r["exit"] for r in extended["commands"]}, "merged extended checks")
    check(source["workflow"]["id"] == run["workflow_id"], "workflow ID")
    verify_jobs(run, run["jobs"], source["candidate"])
    check(run["workflow_sha256"] == source["workflow_sha256"] == sha(Path(WORKFLOW).read_bytes()), "workflow hash")
    check(run["approvals"] and all(r["state"] == "approved" and set(r["environments"]) == {"signing"}
                                  for r in run["approvals"]), "unexpected approval")
    check(source["tested"] == json.loads((RC / "source-changes.json").read_text())["tested_sha"], "tested commit")
    subprocess.run([sys.executable, "-B", RC / "verify_evidence.py"], check=True)
    checksums = (HERE / "SHA256SUMS").read_bytes()
    lines = checksums.decode().splitlines()
    check(len(lines) == 7 and all(re.fullmatch(r"[a-f0-9]{64} [ *][\w.-]+", line) for line in lines),
          "checksum file")
    sums = {line[66:]: line[:64] for line in lines}
    pkg = json.loads((RC / "package-equivalence.json").read_text())
    check(merged["ordinary_artifacts"] == pkg["artifacts"] and merged["installed"] == pkg["installed"] and
          merged["normalized_wheel"] == pkg["normalized_wheel"], "merged builds and install")
    check(merged["wheel_files"] == len(pkg["member_hashes"]) and
          merged["sdist_files"] == len(pkg["sdist_members"]), "rebuilt archive counts")
    check(sums == capture["distributables"] and len(sums) == 7, "checksum identities")
    check(set(sums) == set(SIGNED) | set(FLAT) | set(pkg["artifacts"]), "seven filenames")
    check(all(sums[k] == h for k, h in pkg["artifacts"].items()), "candidate package parity")
    check(all(sums[k] == sha(Path(f).read_bytes()) for k, f in FLAT.items()), "bootstrap parity")
    check(capture["wheel_members"] == len(pkg["member_hashes"]) and
          capture["sdist_members"] == len(pkg["sdist_members"]), "member counts")
    artifacts = read("artifacts.json")
    check(set(artifacts) == {FINAL, INPUTS, *SIGNED.values(), *UNSIGNED.values()}, "six archives")
    check(len({a["id"] for a in artifacts.values()}) == 6, "archive identifiers")
    for a in artifacts.values():
        check(a["run_id"] == run["id"] and a["head_sha"] == run["head_sha"], "archive origin")
        check(a["download_digest_verified"] and re.fullmatch("sha256:[a-f0-9]{64}", a["digest"]), "archive verification")
    for flag in ("exact_candidate_artifacts", "assembly_matches_signed_uploads", "unsigned_replaced", "notes_match"):
        check(capture[flag] is True, flag)
    check(capture["verified_downloads"] == len(artifacts), "download count")
    final = artifacts[FINAL]["members"]
    notes = (HERE / "release-notes.md").read_bytes()
    check(final == {**sums, "release-notes.md": sha(notes), "SHA256SUMS": sha(checksums)}, "assembled members")
    changelog = Path("CHANGELOG.md").read_text().split("## v0.0.4\n", 1)[1].split("\n## ", 1)[0].strip()
    check(notes.decode() == "# Dry-run release — not published to PyPI\n\n## v0.0.4\n\n" + changelog + "\n",
          "dry-run notes")
    for name in SIGNED:
        check(artifacts[SIGNED[name]]["members"] == {name: sums[name]}, "signed upload")
        original = artifacts[UNSIGNED[name]]["members"]
        check(set(original) == {name} and re.fullmatch(r"[0-9a-f]{64}", original[name]) and
              original[name] != sums[name], "unsigned replacement")
    inputs = artifacts[INPUTS]["members"]
    check(len(inputs) == 6 and {Path(k).name: v for k, v in inputs.items()} ==
          {k: final[k] for k in set(final) - set(SIGNED) - {"SHA256SUMS"}}, "build inputs")
    sig = read("signatures.json")
    check(sig["run"] == run["id"] and sig["attempt"] == run["run_attempt"], "signing source")
    check(sig["windows"]["signtool_verified"] and sig["windows"]["timestamp"] == "RFC 3161 SHA256",
          "Windows verification")
    workflow = Path(WORKFLOW).read_text()
    check(("INNO_SETUP_VERSION: '" + sig["windows"]["pinned"] + "'") in workflow and
          "INNO_SETUP_SHA256: " + sig["windows"]["expected_sha256"] in workflow, "pinned build compiler")
    check(sig["windows"]["compiler"] and len(sig["runner_images"]) == 5, "runner and compiler evidence")
    for tool in ("pkgbuild", "productbuild"):
        check(any(line.endswith("/" + tool) for line in sig["macos"]["build_tools"]), tool)
    output = sig["macos"]["signing_output"]
    check(all(s in output for s in ("status: Accepted", "The staple and validate action worked!",
                                     "source=Notarized Developer ID", "The validate action worked!",
                                     "Status: signed by a developer certificate issued by Apple for distribution")),
          "Apple signing and ticket")
    check(sig["macos"]["payload_output"] == "macOS package payload and launcher verified.", "Mac contents")
    stamp = read("local-windows-timestamp.json")
    check(stamp["exe_sha256"] == sums["apparatus-installer.exe"], "local executable")
    check(stamp["sha256_imprint"] == stamp["signature_sha256"] and
          all(re.fullmatch(r"[0-9a-f]{64}", stamp[k]) for k in ("token_sha256", "signature_sha256")),
          "signature timestamp imprint")
    time = datetime.fromisoformat(stamp["timestamp_utc"])
    check(datetime.fromisoformat(run["created_at"].replace("Z", "+00:00")) <= time <=
          datetime.fromisoformat(run["updated_at"].replace("Z", "+00:00")), "signature timestamp outside run")
    job, = [row for row in run["jobs"] if row["name"] == WIN]
    sign, = [row for row in job["steps"] if row["name"] == "Sign the downloaded Windows installer"]
    # Job timestamps are truncated to whole seconds.
    start = datetime.fromisoformat(sign["started_at"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(sign["completed_at"].replace("Z", "+00:00")) + timedelta(seconds=1)
    check(start <= time < end, "timestamp outside signing step")
    verify_recovery(pre, post, run, artifacts, sig, stamp)
    local = read("local-macos.json")
    check(local["package_sha256"] == sums["apparatus-installer.pkg"], "local package")
    check(set(local["observations"]) == {"package_signature", "gatekeeper", "staple", "payload"} and
          all(v["exit"] == 0 and v["expected_output_present"] for v in local["observations"].values()),
          "local Mac checks")
    print("Verified manual rehearsal, signing, seven file hashes, six archives and publication hold")


if __name__ == "__main__":
    verify()
