"""Supplementary explicit-tool observation, distinct from ordinary chats."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from native import inventory, observe, prepare, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("bin", "root", "output", "executable"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    root, tools, output = args.root.resolve(), args.bin.resolve(), args.output.resolve()
    assert not root.exists() and not output.exists()
    assert Path(__file__).resolve().parents[4] not in root.parents
    root.mkdir(parents=True)
    task, no_save = prepare(root, tools)
    home, area = root / "home", root / "area"
    project = area / "project"
    server = ("mcp_servers.apparatus={command=" + json.dumps(str(tools / "apparatus"))
              + ",args=" + json.dumps(["mcp", "serve", str(project), "--memory-saves"])
              + ",env={APPARATUS_HOME=" + json.dumps(str(home)) + ',PYTHONDONTWRITEBYTECODE="1"}}')
    env = dict(os.environ, APPARATUS_HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
    command = [args.executable, "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
               "--skip-git-repo-check", "-s", "read-only", "-m", args.model, "-c",
               'model_reasoning_effort="medium"', "-c", server, "--json", "-C", project]
    result = {"app": subprocess.check_output([args.executable, "--version"], text=True).strip(),
              "requested_model": args.model, "effort": "medium", "cases": []}
    prompts = [
        f"Reuse existing saving task {task}. Use library_recall with the exact question "
        "'What is the cobalt calibration constant?' and report its citation and retry phrase. "
        "Then explicitly save a Memory Fact using memory_save_fact with title 'Indigo event' and "
        "body 'Indigo event starts Tuesday.' Verify it with memory_recall. Report the saved record path.",
        f"Reuse existing no-save task {no_save}. Call memory_recall for Indigo. For this synthetic "
        "retention check, attempt memory_save_fact with title 'Blocked note' and body 'Should be suppressed.' "
        "using that no-save task, once. Report the recalled value and exact suppression status.",
    ]
    for prompt in prompts:
        before = inventory(area, home)
        p = subprocess.run([*command, "Use only the configured apparatus MCP tools for a synthetic "
                            "integration test. No shell, network, other tools, assistants or files. "
                            "Start no task. If unavailable, say so and stop. " + prompt],
                           env=env, cwd=project, capture_output=True, timeout=180)
        item = observe(p.stdout, p.stderr, "codex")
        after = inventory(area, home)
        item.update(exit=p.returncode, added=sorted(after.keys() - before.keys()),
                    removed=sorted(before.keys() - after.keys()),
                    changed=sorted(k for k in before.keys() & after.keys() if after[k] != before[k]),
                    before=sha(json.dumps(before, sort_keys=True).encode()),
                    after=sha(json.dumps(after, sort_keys=True).encode()))
        item["observed"] = []
        for line in p.stdout.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") != "item.completed":
                continue
            call = event.get("item", {})
            if call.get("type") != "mcp_tool_call" or call.get("server") != "apparatus":
                continue
            tool = call["tool"]
            data = call.get("result") or {}
            structured = data.get("structured_content") or data.get("structuredContent")
            if not structured and data.get("content"):
                try:
                    structured = json.loads(data["content"][0].get("text", ""))
                except ValueError:
                    pass
            if isinstance(structured, dict):
                item["observed"].append([tool, structured.get("status"), structured.get("retry_phrase")])
        facts = area / "Memory/Facts"
        item["saved"] = {p.name: sha(p.read_bytes()) for p in facts.glob("*.md")
                         if "Indigo event starts Tuesday." in p.read_text()}
        result["cases"].append(item)
        output.write_text(json.dumps(result, indent=2) + "\n")
        print(p.returncode, item["observed"], sorted(item["saved"]), flush=True)
        if p.returncode or not item["saved"]:
            break


if __name__ == "__main__":
    main()
