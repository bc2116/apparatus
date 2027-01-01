"""Offline validation of the retained synthetic 0.0.4 candidate evidence."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
VERSION = "0.0.4"


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify():
    manifest = read("manifest.json")
    files = {p.name for p in HERE.iterdir() if p.is_file() and p.name != "manifest.json"}
    require(files == set(manifest), "unexpected or missing evidence file")
    for name, digest in manifest.items():
        require(not (HERE / name).is_symlink() and sha(HERE / name) == digest, name)
    source = read("source-changes.json")
    inputs = read("source-inputs.json")
    selected = [
        "packages/apparatus-core", "starter", "tools/build_payload.py", "uv.lock", "pyproject.toml",
        "installer/windows", "installer/macos", ".github/workflows/release.yml", ".gitignore",
        "CHANGELOG.md", "packages/apparatus-mailbox-survey/pyproject.toml",
        "tools/installer_acceptance/acceptance.py",
    ]
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *selected], cwd=ROOT, text=True,
    ).rstrip("\0").split("\0")
    require(set(tracked) == set(inputs) | set(source["release_inputs"]), "tracked input set")
    for name, expected in {**inputs, **source["release_inputs"]}.items():
        path = ROOT / name
        require(path.resolve().is_relative_to(ROOT) and not path.is_symlink(), name)
        require(sha(path) == expected, f"source parity changed for {name}")
    base = read("results.json")
    pkg = read("package-equivalence.json")
    require(base["source_sha"] == pkg["source_sha"] == source["tested_sha"], "tested revision")
    require(re.fullmatch("[a-f0-9]{40}", source["tested_sha"]), "invalid source SHA")
    readiness = ROOT / "docs/certification/evidence/core-readiness-2026-10-12/run.py"
    require(base["runner_sha256"] == sha(readiness), "runner")
    require(base["result"] == "pass" and base["wheel"]["version"] == VERSION, "core version")
    require(base["wheel"]["repeated_bytes_equal"] and base["payload"]["repeated_bytes_equal"], "repeat")
    require(pkg["normalized_wheel"] == base["wheel"]["sha256"] and pkg["members_identical"], "normalized wheel")
    require(pkg["artifacts"] == source["artifacts"], "package hashes")
    require(pkg["artifacts"][f"apparatus-payload-{VERSION}.zip"] == base["payload"]["sha256"], "payload")
    runtime = read("wheel-source-verification.json")
    for prefix, members in [("", pkg["member_hashes"]), ("src/", pkg["sdist_members"])]:
        actual = {k.removeprefix(prefix): v for k, v in members.items() if k.startswith(prefix + "apparatus_core/")}
        require(actual == runtime, "runtime members differ")
    for name, value in runtime.items():
        require(inputs["packages/apparatus-core/src/" + name] == value, name)
        if name.startswith("apparatus_core/starter/"):
            require(inputs[name.removeprefix("apparatus_core/")] == value, name)
    for name, value in pkg["sdist_members"].items():
        if name != "PKG-INFO":
            source_name = name if name == ".gitignore" else "packages/apparatus-core/" + name
            require(sha(ROOT / source_name) == value, name)
    require(pkg["installed"]["fresh_init_and_check"], "fresh install")
    require(pkg["installed"]["distribution"] == pkg["installed"]["runtime"] == VERSION, "identity")
    require(pkg["installed"]["aliases"] == {"ap": VERSION, "apparatus": VERSION}, "aliases")
    require(source["public_003"] == pkg["public"], "baseline")
    require(source["checked_public_version"] == "0.0.3" and source["candidate_unused"], "collision")
    commands = read("commands.json")
    failures = {cmd["label"]: cmd["return_code"] for cmd in commands if cmd["return_code"]}
    require(len(commands) == 49 and failures == {
        "library-malformed-pdf": 1, "no-save-managed-write-refused": 1,
        "backup-export-leaf-link": 2, "backup-export-alias-inside": 2,
    }, "core command outcomes")
    cases = base["cases"]
    deltas = read("inventory-deltas.json")
    for alias in ("ap", "apparatus"):
        item = cases["init-" + alias]
        require(item["repeat_exact_inventory_equal"] and item["shim_bytes_restored"], alias)
        repeat = deltas[alias + "-repeat"]
        require(repeat["before"] == repeat["after"], alias)
        require("CLAUDE.md" in deltas[alias + "-repair"]["added"], "missing shim")
    require(all(cases["saving-task-resume"].values()), "resume")
    require(all(cases["library"].values()) and cases["library"]["malformed_pdf_exit"] == 1, "Library")
    for alias in ("canonical", "system-alias", "leaf-link", "alias-inside"):
        case = cases["backup-" + alias]
        delta = deltas["backup-" + alias]
        require(case["archive_count"] == int(alias in {"canonical", "system-alias"}), alias)
        if not case["archive_count"]:
            require(delta["before"] == delta["after"], alias)
        else:
            require(case["protected_exact_inventory_equal"] and case["project_and_originals_excluded"], alias)
    refusal = deltas["no-save-refusal"]
    require(refusal["before"] == refusal["after"], "no-save managed write")
    output = deltas["no-save-output"]
    note = "continuation-area/project/requested-note.md"
    parent = note.rsplit("/", 1)[0]
    require(output["before"] == refusal["before"] and not output["removed"], "requested output")
    require(list(output["added"]) == [note] and list(output["changed"]) == [parent], "no-save delta")
    require(output["added"][note]["sha256"] == sha(HERE / "requested-note.md"), "requested note")
    require(len(deltas) == 10 and len(read("readiness-inputs.json")) == 27, "runner evidence")
    dependencies = read("distributions.json")
    require(dependencies["apparatus-core"]["version"] == VERSION, "installed version")
    require(dependencies["pypdf"]["version"] == pkg["installed"]["pypdf"], "PDF version")
    require(read("dependency-wheel-hashes.json")["apparatus_core-0.0.4-py3-none-any.whl"]
            == pkg["normalized_wheel"], "dependency wheel")
    extended = read("extended.json")
    require(extended["result"] == "pass" and all(all(v.values()) for v in extended["cases"].values()), "extended")
    up = read("installed.json")
    repeat = read("installed-repeat.json")
    for sample in (up, repeat):
        cmd = sample["commands"][5]
        require(cmd[:2] == ["apparatus", "--task"] and
                re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", cmd[2]), "task ID")
    require(up["commands"][5][2] != repeat["commands"][5][2], "independent upgrade tasks")
    repeat["commands"][5][2] = up["commands"][5][2]
    require(up == repeat, "repeat upgrade outcomes")
    require(up["ordinary_wheel"] == pkg["artifacts"][f"apparatus_core-{VERSION}-py3-none-any.whl"], "ordinary")
    require(up["public_wheel"] == pkg["public"]["apparatus_core-0.0.3-py3-none-any.whl"], "public wheel")
    require(up["passed"] and up["read_only_equal"] and up["no_save_equal"], "installed boundaries")
    require(all(up["versions"][k] == VERSION for k in ("package", "runtime", "apparatus", "ap")),
            "upgraded versions")
    require(up["versions"]["pypdf"] == pkg["installed"]["pypdf"], "upgraded PDF dependency")
    require(len(up["commands"]) == 47 and [cmd for cmd in up["commands"] if cmd[-1]] == [
        ["apparatus", "mcp", "serve", "$RUN/area", 2],
        ["apparatus", "render", "$RUN/area/project", 1],
    ], "expected pre-upgrade and conflict exits")
    require(up["default"] == ["library_recall", "memory_recall", "resume_brief"], "read tools")
    require(up["opt_in"] == up["default"] + [
        "task_start", "task_no_memory", "memory_save_fact", "memory_save_person", "memory_save_decision",
    ], "write tools")
    require(up["suppressed"] == ["not_saved"] * 3 and len(up["saved"]) == 3, "suppression")
    require(up["fresh_process_recall"] == "matched" and up["stale"]["status"] == "partial", "coverage")
    require(up["upgrade"]["initial"] == [0, 0] and up["upgrade"]["rendered"] == [7, 7], "pointers")
    for key in ("stock_welcome_updated", "area_identity_preserved", "sibling_unchanged", "repeat_unchanged",
                "removal_preserved", "conflict_preserved"):
        require(up["upgrade"][key], key)
    require([q[1:] for q in up["baseline_question_and_keywords"]] == [["abstained", "grounded"]] * 3, "baseline questions")
    answers = up["cli_and_tools"]
    require([r["status"] for r in answers] == ["grounded"] * 3 + ["abstained"] * 4, "recall")
    require([r["question"] for r in answers[:3]] == [q[0] for q in up["baseline_question_and_keywords"]],
            "paired questions")
    require([r.get("retry_phrase") for r in answers] == [
        "cobalt calibration constant", "larch shipping cutoff", "RX-417 pump pressure",
        "cobalt calibration warranty", "larch shipping address", "RX-418 pump pressure", None,
    ], "retained terms and suppressed negative rewrite")
    require(all(not r["evidence"] for r in answers[3:]) and
            all(r["coverage"]["status"] == "complete" for r in answers), "negative controls")
    require(up["stale"]["sources"] == [{"reason": "stale", "source_path": "Library/guide.txt"}],
            "source exclusion")
    for row, expected in zip(answers, ("17", "Tuesday", "28 psi")):
        require(row["retry_phrase"] and expected in row["evidence"][0]["snippet"], "answer")
        require(row["evidence"][0]["source"] == "Library/guide.txt", "citation")
    for app in ("codex", "claude"):
        native = read(app + ".json")
        require(native["ordinary_wheel"] == up["ordinary_wheel"], "app identity")
        first, follow = native["cases"]
        require(first["after_sha256"] == follow["before_sha256"], "continuity between chats")
        require(native["app"] == app and first["exit"] == follow["exit"] == 0, app)
        require(len(first["facts"]) == 1 and first["facts"] == follow["facts"], "saved Fact")
        require("17" in first["deliverable"] and "Library/guide.txt" in first["deliverable"], "grounding")
        require(next(iter(first["facts"])) in follow["deliverable"], "record citation")
        require("printed handouts" in follow["deliverable"].lower(), "continuation")
        require(follow["added"] == ["area/project/followup.md"] and not follow["removed"], "continuation files")
        require(follow["changed"] == ["area/project"], "continuation metadata")
        for case in (first, follow):
            require(len(case["deliverable"].encode()) <= 8192, "oversized deliverable")
            require(hashlib.sha256(case["deliverable"].encode()).hexdigest() == case["deliverable_hash"], "artifact")
    require(read("directed.json")["ordinary_wheel"] == up["ordinary_wheel"], "MCP identity")
    direct, denied = read("directed.json")["cases"]
    require(direct["after"] == denied["before"], "continuity between tool calls")
    require(direct["observed"] == [
        ["library_recall", "grounded", "cobalt calibration constant"],
        ["memory_save_fact", "saved", None], ["memory_recall", "matched", None],
    ], "directed save")
    require(denied["observed"] == [
        ["memory_recall", "matched", None], ["memory_save_fact", "not_saved", None],
    ], "directed suppression")
    require(denied["before"] == denied["after"] and denied["saved"] == direct["saved"], "directed integrity")
    require(len(denied["saved"]) == 1 and direct["exit"] == denied["exit"] == 0, "directed Fact")
    print("Verified", len(files), "evidence files,", len(inputs), "source inputs and",
          len(pkg["member_hashes"]), "wheel members")


if __name__ == "__main__":
    verify()
