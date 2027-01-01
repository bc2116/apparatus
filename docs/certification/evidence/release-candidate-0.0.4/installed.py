"""Exercise both installed CLIs, an in-place upgrade and local tools on synthetic files."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

VERSION = "0.0.4"
OLD = "c2d765d45cff226d89c94509dce6c1ba45b226defb40a27e276aba5bece7f0fa"
QUESTIONS = [
    ("What is the cobalt calibration constant?", "cobalt calibration constant", "17"),
    ("When is the larch shipping cutoff?", "larch shipping cutoff", "Tuesday"),
    ("What is the RX-417 pump pressure?", "RX-417 pump pressure", "28 psi"),
]
CONTROLS = [
    "What is the cobalt calibration warranty?", "When is the larch shipping address?",
    "What is the RX-418 pump pressure?", "What is not the RX-417 pump pressure?",
]
READ = ["library_recall", "memory_recall", "resume_brief"]
WRITERS = ["memory_save_fact", "memory_save_person", "memory_save_decision"]
EXTRA = ["task_start", "task_no_memory", *WRITERS]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root):
    return {
        p.relative_to(root).as_posix(): [p.stat().st_mode, p.stat().st_mtime_ns,
                                        sha(p) if p.is_file() else None]
        for p in sorted(root.rglob("*"))
    }


def pointers(root):
    return [len(list(root.glob(prefix + "/skills/*/SKILL.md"))) for prefix in (".agents", ".claude")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("old", "wheel", "dependencies", "run", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    root, output = args.run.resolve(), args.output.resolve()
    assert not root.exists() and not output.exists()
    source = Path(__file__).resolve().parent
    if (source / "installed.py").exists() and source.name == "release-candidate-0.0.4":
        assert source.parents[3] not in root.parents
    assert root not in output.parents
    old, wheel, deps = [p.resolve(strict=True) for p in (args.old, args.wheel, args.dependencies)]
    assert sha(old) == OLD
    area, home, envdir = root / "area", root / "home", root / "venv"
    project, sibling = area / "project", area / "sibling"
    external = root / "outside"
    external.mkdir(parents=True)
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(APPARATUS_HOME=str(home), PYTHONDONTWRITEBYTECODE="1",
               UV_NO_CONFIG="1", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    tools = envdir / "bin"
    exe = tools / "apparatus"
    result = {"ordinary_wheel": sha(wheel), "public_wheel": sha(old), "commands": []}

    def invoke(*command, expected=0, stdin=None):
        proc = subprocess.run(list(map(str, command)), cwd=external, input=stdin, env=env,
                              text=True, capture_output=True, timeout=180)
        label = [str(a).replace(str(root), "$RUN") for a in command[1:]]
        if command[0] in (exe, tools / "ap"):
            result["commands"].append([command[0].name, *label, proc.returncode])
        assert proc.returncode == expected, (Path(command[0]).name, label[0], proc.returncode)
        return proc.stdout

    def cli(*args, **kwargs):
        return invoke(exe, *args, **kwargs)

    def install(package):
        invoke("uv", "pip", "install", "--no-index", "--find-links", deps,
               "--python", tools / "python", package)

    def rpc(calls=(), saves=False):
        messages = [
            {"method": "initialize", "id": 1, "params": {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "qualification", "version": "1"},
            }},
            {"method": "notifications/initialized"},
            {"method": "tools/list", "id": 2},
        ]
        for num, (name, arguments) in enumerate(calls, 3):
            messages.append({"method": "tools/call", "id": num,
                             "params": {"name": name, "arguments": arguments}})
        request = "".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in messages)
        raw = cli("mcp", "serve", project, *(["--memory-saves"] if saves else []), stdin=request)
        replies = [json.loads(line) for line in raw.splitlines()]
        assert [r["id"] for r in replies] == list(range(1, len(calls) + 3))
        intro = replies[0]["result"]
        assert intro["protocolVersion"] == "2025-11-25"
        assert intro["serverInfo"]["version"] == VERSION
        names = [row["name"] for row in replies[1]["result"]["tools"]]
        assert names == READ + (EXTRA if saves else [])
        result["opt_in" if saves else "default"] = names
        answers = []
        for reply in replies[2:]:
            tool = reply["result"]
            assert not tool["isError"]
            item = tool["structuredContent"]
            assert json.loads(tool["content"][0]["text"]) == item
            answers.append(item)
        return answers

    def state():
        return snapshot(area), snapshot(home)

    try:
        invoke("uv", "venv", "--python", sys.executable, envdir)
        install(old)
        assert cli("--version").strip() == "0.0.3"
        cli("init", area)
        for folder in (project, sibling):
            folder.mkdir()
            cli("project", "bind", folder, "--workspace", area)
            assert pointers(folder) == [0, 0]
        uid = sha(area / "System/workspace.yaml")
        original = area / "Library/guide.txt"
        original.write_text("Cobalt calibration constant equals 17.\n"
                            "Larch shipping cutoff falls on Tuesday.\n"
                            "RX-417 pump pressure equals 28 psi.\n", encoding="utf-8")
        task = json.loads(cli("task", "start", area, "--save-memory"))["task_id"]
        cli("--task", task, "library", "ingest", area)
        before_queries = []
        for question, subject, answer in QUESTIONS:
            miss = json.loads(cli("recall", area, question, "--json"))
            hit = json.loads(cli("recall", area, subject, "--json"))
            assert miss["status"] == "abstained" and hit["status"] == "grounded"
            assert answer in hit["evidence"][0]["snippet"]
            before_queries.append([question, miss["status"], hit["status"]])
        result["baseline_question_and_keywords"] = before_queries
        cli("mcp", "serve", area, expected=2, stdin="")
        body = area / ".agents/skills/apparatus-research-and-summarize/SKILL.md"
        custom = body.read_bytes() + b"\nKeep this project-specific example.\n"
        body.write_bytes(custom)
        old_links = [snapshot(p) for p in (project, sibling)]
        install(wheel)
        installed = json.loads(invoke(
            tools / "python", "-I", "-B", "-c",
            "import importlib.metadata as m, apparatus_core as a, json, pathlib, sys\n"
            "assert pathlib.Path(a.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix))\n"
            "print(json.dumps([m.version('apparatus-core'), a.__version__, m.version('pypdf')]))",
        ))
        aliases = [invoke(tools / name, "--version").strip() for name in ("apparatus", "ap")]
        assert installed[:2] + aliases == [VERSION] * 4
        result["versions"] = {"package": installed[0], "runtime": installed[1],
                              "pypdf": installed[2], "apparatus": aliases[0], "ap": aliases[1]}
        assert "apparatus render PROJECT" in cli("init", area)
        assert [snapshot(p) for p in (project, sibling)] == old_links
        assert body.read_bytes() == custom and sha(area / "System/workspace.yaml") == uid
        assert pointers(area) == [7, 7]
        with zipfile.ZipFile(wheel) as z:
            assert (area / "Welcome.md").read_bytes() == z.read("apparatus_core/starter/payload/Welcome.md")
        cli("check", project)
        cli("render", project)
        assert pointers(project) == [7, 7]
        rendered = snapshot(project)
        cli("render", project)
        assert snapshot(project) == rendered
        cli("check", project)
        cli("render", project, "--remove-skill-adapters")
        assert pointers(project) == [0, 0]
        cli("check", project)
        cli("init", area)
        assert pointers(project) == [0, 0]
        occupant = project / ".claude/skills/apparatus-welcome/SKILL.md"
        occupant.parent.mkdir(parents=True)
        occupant.write_bytes(b"Local project file.\n")
        conflict = cli("render", project, expected=1)
        assert "conflict" in conflict.lower() and occupant.read_bytes() == b"Local project file.\n"
        assert snapshot(sibling) == old_links[1] and body.read_bytes() == custom
        result["upgrade"] = {"stock_welcome_updated": True, "custom_skill_hash": sha(body),
                             "area_identity_preserved": True, "sibling_unchanged": True,
                             "initial": [0, 0], "rendered": [7, 7], "repeat_unchanged": True,
                             "removal_preserved": True, "conflict_preserved": True}
        fresh = root / "fresh"
        invoke(tools / "ap", "init", fresh)
        assert pointers(fresh) == [7, 7]
        cli("check", fresh)
        before = state()
        questions = [q for q, _, _ in QUESTIONS] + CONTROLS
        answers = rpc([("library_recall", {"question": q}) for q in questions] +
                      [("resume_brief", {})])
        assert answers.pop()["status"] == "complete"
        evidence = []
        for index, (question, answer) in enumerate(zip(questions, answers)):
            item = json.loads(cli("recall", area, question, "--json"))
            for key in ("status", "question", "coverage", "threshold", "evidence", "retry_phrase"):
                assert item.get(key) == answer.get(key), (question, key)
            assert item["coverage"]["status"] == "complete"
            if index < len(QUESTIONS):
                _, phrase, expected = QUESTIONS[index]
                assert item["status"] == "grounded" and item["retry_phrase"] == phrase
                citation, = item["evidence"]
                assert citation["source"] == "Library/guide.txt" and expected in citation["snippet"]
                keyword = json.loads(cli("recall", area, phrase, "--json"))
                assert keyword["status"] == "grounded" and "retry_phrase" not in keyword
            else:
                assert item["status"] == "abstained" and not item["evidence"]
                assert "No matching evidence for this query." in cli("recall", area, question)
            evidence.append({k: item[k] for k in item if k != "generated_at"})
        assert state() == before
        result.update(cli_and_tools=evidence, read_only_equal=True)
        original.write_text("Updated source. Re-ingest is required.\n", encoding="utf-8")
        before = state()
        stale, = rpc([("library_recall", {"question": QUESTIONS[0][0]})])
        assert stale["coverage"]["status"] == "partial" and "stale" in json.dumps(stale["coverage"])
        assert stale["status"] == "abstained" and not stale["evidence"] and state() == before
        result["stale"] = stale["coverage"]
        started, = rpc([("task_start", {"memory": "save"})], saves=True)
        task = started["task_id"]
        assert started["memory"] == "save"
        writes = list(zip(WRITERS, [
            {"title": "Indigo schedule", "body": "Indigo rehearsal begins Friday."},
            {"name": "Practice Coordinator", "body": "Owns the synthetic workshop."},
            {"title": "Use paper", "date": "2026-12-31", "body": "Use blank paper."},
        ]))
        calls = [(name, dict(args, task_id=task)) for name, args in writes]
        saved = rpc(calls, saves=True)
        records = {}
        for item, (_, fields) in zip(saved, writes):
            path = area / item["record_path"]
            assert item["status"] == "saved" and path.resolve().is_relative_to(area.resolve())
            assert fields["body"] in path.read_text(encoding="utf-8")
            records[item["record_path"]] = sha(path)
        assert len(records) == 3
        before = state()
        memory, = rpc([("memory_recall", {"query": "Indigo"})])
        assert memory["status"] == "matched" and "Friday" in json.dumps(memory)
        assert state() == before
        stopped, = rpc([("task_no_memory", {"task_id": task})], saves=True)
        assert stopped == {"task_id": task, "memory": "no-save"}
        before = state()
        denied = rpc(calls, saves=True)
        assert [r["status"] for r in denied] == ["not_saved"] * 3
        assert state() == before
        result.update(saved=records, fresh_process_recall=memory["status"],
                      suppressed=[r["status"] for r in denied], no_save_equal=True, passed=True)
    finally:
        output.parent.mkdir(exist_ok=True, parents=True)
        output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
