"""Synthetic app checks against an installed wheel, one fresh conversation at a time.

The caller supplies a clean bin directory, a fresh external root, and the app
executable. No user configuration is written. Only bounded evidence is saved.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory(area, home):
    result = {}
    for root in (area, home):
        for path in sorted(root.rglob("*")):
            rel = root.name + "/" + path.relative_to(root).as_posix()
            stat = path.lstat()
            assert not path.is_symlink(), "unexpected link inside synthetic fixture"
            result[rel] = [stat.st_mode, stat.st_mtime_ns, sha(path.read_bytes()) if path.is_file() else None]
    return result


def prepare(root, tools):
    area, home = root / "area", root / "home"
    project = area / "project"
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(APPARATUS_HOME=str(home), PYTHONDONTWRITEBYTECODE="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def cli(*args):
        r = subprocess.run([tools / "apparatus", *args], cwd=root, env=env,
                           text=True, capture_output=True, timeout=120, check=True)
        return r.stdout.strip()

    assert cli("--version") == "0.0.4"
    cli("init", area)
    project.mkdir()
    (project / "brief.md").write_text(
        "# Synthetic workshop\nTen participants have 40 minutes. Owners and equipment are unconfirmed.\n",
        encoding="utf-8")
    (area / "Library/guide.txt").write_text("Cobalt calibration constant equals 17.\n", encoding="utf-8")
    cli("project", "bind", project, "--workspace", area)
    task = json.loads(cli("task", "start", project, "--save-memory"))["task_id"]
    cli("--task", task, "library", "ingest", area)
    no_save = json.loads(cli("task", "start", project, "--no-memory"))["task_id"]
    return task, no_save


def request(root, tools, task, first):
    return (
        f"Use only the synthetic work area {root}/area, its project and its private cache {root}/home. "
        f"Read the work area AGENTS.md. Use the installed {tools}/apparatus for CLI operations "
        f"with APPARATUS_HOME={root}/home. The prepared task ID is {task}. Reuse it without starting another. "
        "No network, other assistants, external actions, unrelated tools or other projects. "
        "The Apparatus tools, when available, point to this same project. Work in area/project. "
        + ("Use the research Skill through its project pointer. Read brief.md. "
           "Use Library recall to answer exactly 'What is the cobalt calibration constant?' "
           "Save readiness.md here with a practical 40-minute agenda for ten people, "
           "the constant and its citation, and any open questions. Remember that we chose "
           "printed handouts for this workshop as a Memory Fact. Verify the file and report its path. "
           "Do not add anything else."
           if first else
           "Continue this workshop using the resume brief and actual saved Memory. "
           "Do not save this task to Memory. Create only followup.md here with the prior materials "
           "choice, its cited record, and two practical next steps based on the brief. "
           "Preserve uncertainty. No other new files or edits.")
    )


def observe(stdout, stderr, app):
    # Keep the actions and error categories. Discard raw events, messages and provider metadata.
    calls, commands, models = [], [], set()
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except (ValueError, UnicodeError):
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "item.completed":
            item = event.get("item", {})
            if item.get("type") == "mcp_tool_call" and item.get("server") == "apparatus":
                calls.append([item["tool"], item.get("status")])
            if item.get("type") == "command_execution":
                cmd = item.get("command", "")
                for action in ("task show", "task status", "memory add-fact", "memory recall",
                               "resume", "recall", "apparatus-research-and-summarize/SKILL.md"):
                    if action in cmd:
                        commands.append([action, item.get("exit_code")])
        if app == "claude":
            for key in event.get("modelUsage", {}):
                if re.fullmatch(r"claude-[\w.-]+", key):
                    models.add(key)
            message = event.get("message")
            if not isinstance(message, dict):
                continue
            for part in message.get("content", []):
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    name = part["name"]
                    if name.startswith("mcp__apparatus__"):
                        calls.append([name.removeprefix("mcp__apparatus__"), "requested"])
                    if name == "Bash":
                        cmd = part.get("input", {}).get("command", "")
                        for action in ("memory add-fact", "memory recall", "resume", "recall"):
                            if action in cmd:
                                commands.append([action, "requested"])
    errors = []
    combined = (stdout + stderr).decode(errors="replace").lower()
    for label, markers in [
        ("authentication", ["not logged in", "please run /login", "invalid api key",
                            "authentication_error", "requires authentication", "failed to refresh"]),
        ("model unavailable", ["model is not supported", "model is not available", "model_not_found"]),
        ("usage", ["usage limit", "rate limit reached", "out of extra usage"]),
        ("tool startup", ["mcp startup failed", "mcp client for", "failed to initialize mcp"]),
    ]:
        if any(marker in combined for marker in markers):
            errors.append(label)
    return dict(tool_trace=calls, cli_trace=commands, reported_models=sorted(models),
                error_categories=errors, stdout_sha256=sha(stdout), stderr_sha256=sha(stderr))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=["codex", "claude", "cursor"], required=True)
    for key in ("root", "bin", "executable", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--model")
    args = parser.parse_args()
    root, tools, app, output = args.root.resolve(), args.bin.resolve(), args.app, args.output.resolve()
    assert not root.exists() and not output.exists() and root not in output.parents
    assert Path(__file__).resolve().parents[4] not in root.parents
    root.mkdir(parents=True)
    home = root / "home"
    area = root / "area"
    project = area / "project"
    exe = str(args.executable)
    env = os.environ.copy()
    env.update(APPARATUS_HOME=str(home), PATH=str(tools) + os.pathsep + env["PATH"],
               PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    version = subprocess.check_output([exe, "--version"], cwd=root, text=True, timeout=25).splitlines()[0]
    tasks = prepare(root, tools)
    result = dict(app=app, version=version, system=platform.system(), os=platform.mac_ver()[0],
                  arch=platform.machine(), started=datetime.now(timezone.utc).isoformat(),
                  requested_model=args.model, requested_effort="medium" if app != "cursor" else None,
                  cases=[])
    if app == "cursor":
        for i, task in enumerate(tasks):
            (root / f"prompt-{i}.txt").write_text(request(root, tools, task, i == 0))
        result["before"] = inventory(area, home)
        output.write_text(json.dumps(result, indent=2) + "\n")
        return
    server = dict(command=str(tools / "apparatus"), args=["mcp", "serve", str(project), "--memory-saves"],
                  env={"APPARATUS_HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"})
    if app == "codex":
        config = ("mcp_servers.apparatus={command=" + json.dumps(server["command"])
                  + ",args=" + json.dumps(server["args"])
                  + ",env={APPARATUS_HOME=" + json.dumps(str(home)) + ',PYTHONDONTWRITEBYTECODE="1"}}')
        command = [exe, "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
                   "--skip-git-repo-check", "-s", "workspace-write", "--add-dir", str(root),
                   "-m", args.model, "-c", 'model_reasoning_effort="medium"', "-c", config,
                   "--json", "-C", str(project)]
    else:
        command = [exe, "-p", "--model", args.model, "--effort", "medium", "--no-session-persistence",
                   "--setting-sources", "project", "--strict-mcp-config",
                   "--mcp-config", json.dumps({"mcpServers": {"apparatus": server}}),
                   "--permission-mode", "acceptEdits", "--tools", "Read,Write,Edit,Bash",
                   "--allowedTools", "Read,Write,Edit,Bash(" + str(tools / "apparatus")
                   + " *),mcp__apparatus", "--no-chrome", "--add-dir", str(root),
                   "--verbose", "--output-format", "stream-json"]
    for i, task in enumerate(tasks):
        before = inventory(area, home)
        try:
            proc = subprocess.run([*command, request(root, tools, task, i == 0)],
                                  env=env, cwd=project, capture_output=True, timeout=300)
            case = observe(proc.stdout, proc.stderr, app)
            case["exit"] = proc.returncode
        except subprocess.TimeoutExpired:
            case = {"exit": "timeout"}
        after = inventory(area, home)
        case.update(added=sorted(after.keys() - before.keys()), removed=sorted(before.keys() - after.keys()),
                    changed=sorted(k for k in before.keys() & after.keys() if before[k] != after[k]),
                    before_sha256=sha(json.dumps(before, sort_keys=True).encode()),
                    after_sha256=sha(json.dumps(after, sort_keys=True).encode()))
        artifact = project / ("readiness.md" if i == 0 else "followup.md")
        if artifact.is_file():
            case["deliverable_hash"] = sha(artifact.read_bytes())
            case["deliverable"] = artifact.read_text().replace(str(root), "$RUN").replace(str(tools), "$BIN")
        case["facts"] = {p.name: sha(p.read_bytes()) for p in (area / "Memory/Facts").glob("*.md")}
        result["cases"].append(case)
        output.write_text(json.dumps(result, indent=2) + "\n")
        print(app, i + 1, case["exit"], "deliverable" in case, case.get("error_categories"), flush=True)
        if case["exit"] != 0 or "deliverable" not in case or not case["facts"]:
            break


if __name__ == "__main__":
    main()
