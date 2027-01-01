"""Verify the blocked first attempt offline. This cannot certify a release."""
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys

from capture import FLAT, INPUTS, SIGNED, UNSIGNED, WIN
from blocked import ARCHIVES, EXE, MAC, PKG, check_jobs, check_time
from observe import EXPECTED, RC, WORKFLOW, check, sha

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text())


def verify():
    actual = {p.name: sha(p.read_bytes()) for p in HERE.iterdir()
              if p.is_file() and p.name != "manifest.json"}
    check(actual == read("manifest.json"), "manifest")
    check(not any(p.is_symlink() for p in HERE.iterdir()), "unexpected link")
    pre, post = read("before.json"), read("after-attempt-1.json")
    run = read("attempt-1.json")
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
    jobs = check_jobs(run)
    check(datetime.fromisoformat(pre["observed"]) <= datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
          <= datetime.fromisoformat(run["updated_at"].replace("Z", "+00:00"))
          <= datetime.fromisoformat(post["observed"]), "observation times")
    check(run["workflow_sha256"] == source["workflow_sha256"] == sha(Path(WORKFLOW).read_bytes()), "workflow hash")
    check(run["approvals"] and all(r["state"] == "approved" and set(r["environments"]) == {"signing"}
                                  for r in run["approvals"]), "unexpected approval")
    check(source["tested"] == json.loads((RC / "source-changes.json").read_text())["tested_sha"], "tested commit")
    subprocess.run([sys.executable, "-B", RC / "verify_evidence.py"], check=True)
    pkg = json.loads((RC / "package-equivalence.json").read_text())
    check(merged["ordinary_artifacts"] == pkg["artifacts"] and merged["installed"] == pkg["installed"] and
          merged["normalized_wheel"] == pkg["normalized_wheel"], "merged builds and install")
    check(merged["wheel_files"] == len(pkg["member_hashes"]) and
          merged["sdist_files"] == len(pkg["sdist_members"]), "rebuilt archive counts")
    catalog = read("archives-1.json")
    check(set(catalog) == ARCHIVES and len({x["id"] for x in catalog.values()}) == 4, "four archives")
    for a in catalog.values():
        check(a["run_id"] == run["id"] and a["head_sha"] == run["head_sha"], "origin")
        check(a["download_digest_verified"] and re.fullmatch(r"sha256:[a-f0-9]{64}", a["digest"]),
              "download digest")
        check(all(re.fullmatch(r"[a-f0-9]{64}", v) for v in a["members"].values()), "member digests")
    expected = {**pkg["artifacts"], **{k: sha(Path(p).read_bytes()) for k, p in FLAT.items()}}
    body = Path("CHANGELOG.md").read_text().split("## v0.0.4\n", 1)[1].split("\n## ", 1)[0].strip()
    expected["release-notes.md"] = sha(("# Dry-run release — not published to PyPI\n\n## v0.0.4\n\n"
                                         + body + "\n").encode())
    uploaded = catalog[INPUTS]["members"]
    check(len(uploaded) == 6 and {Path(k).name: v for k, v in uploaded.items()} == expected,
          "build inputs and dry-run notes")
    stamp = read("windows-timestamp-1.json")
    check(catalog[SIGNED[EXE]]["members"] == {EXE: stamp["exe_sha256"]}, "signed executable")
    check(all(set(catalog[n]["members"]) == {k} for k, n in UNSIGNED.items()) and
          catalog[UNSIGNED[EXE]]["members"][EXE] != stamp["exe_sha256"], "unsigned files")
    check_time(jobs[WIN], stamp)
    check(all(re.fullmatch(r"[a-f0-9]{64}", stamp[key]) for key in ("signature_sha256", "token_sha256")),
          "signature digests")
    observations = read("observations-1.json")
    check(len(observations["runner_images"]) == 5 and MAC in observations["runner_images"] and
          observations["compiler"], "build tools")
    for tool in ("pkgbuild", "productbuild"):
        check(any(row.endswith("/" + tool) for row in observations["mac_build"]), tool)
    check(observations["observations"] == {
        "windows_signtool_success": True, "mac_productsign_wrote_package": True,
        "apple_http_status": 403, "agreement": "missing or expired",
        "notarization_confirmed": False, "staple_confirmed": False, "signed_mac_upload": False,
        "final_archive": False,
    }, "unexpected signing result")
    check(SIGNED[PKG] not in catalog, "unexpected Mac upload")
    print("Verified blocked attempt 1, Windows timestamp, four downloads and publication hold.")
    print("Rehearsal incomplete. Mac notarization and final assembly remain outstanding.")


if __name__ == "__main__":
    verify()
