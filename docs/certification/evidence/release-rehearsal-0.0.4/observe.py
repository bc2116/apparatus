"""Read-only candidate, release input, environment and publication checks."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
import re

REPO = "bc2116/apparatus"
VERSION = "0.0.4"
RC = Path("docs/certification/evidence/release-candidate-0.0.4")
WORKFLOW = ".github/workflows/release.yml"
EXPECTED = {
    "APPARATUS_SIGN_MACOS": "enabled",
    "APPARATUS_SIGN_WINDOWS": "enabled",
    "APPARATUS_WINDOWS_SIGNING_PROVIDER": "azure-artifact-signing",
}


def check(condition, label):
    if not condition:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*cmd):
    return subprocess.check_output(["git", *cmd], text=True).strip()


def api(path, query=None):
    cmd = ["gh", "api", f"repos/{REPO}/{path}"]
    if query:
        cmd.extend(["--jq", query])
    return json.loads(subprocess.check_output(cmd))


def public():
    tags = api("tags?per_page=100", "[.[] | {name,sha:.commit.sha}]")
    releases = api("releases?per_page=100", "[.[] | {tag:.tag_name,draft,published_at,assets:[.assets[]|{name,digest}]|sort_by(.name)}]")
    check(max(len(tags), len(releases)) < 100, "pagination required")
    with urllib.request.urlopen("https://pypi.org/pypi/apparatus-core/json", timeout=30) as response:
        meta = json.load(response)
    versions = {name: {item["filename"]: item["digests"]["sha256"] for item in rows}
                for name, rows in meta["releases"].items()}
    check(meta["info"]["version"] == "0.0.3", "published version changed")
    check(not set([VERSION, "v" + VERSION]).intersection(
        [r["name"] for r in tags] + [r["tag"] for r in releases] + list(versions)), "version collision")
    check(not git("ls-remote", "--refs", "origin", "refs/tags/v" + VERSION), "remote tag exists")
    return {"tags": sorted(tags, key=lambda r: r["name"]),
            "releases": sorted(releases, key=lambda r: r["tag"]),
            "pypi": versions, "current": meta["info"]["version"]}


def switches():
    values = api("actions/variables?per_page=100", '[.variables[] | select(.name == "APPARATUS_RELEASE_MODE" or .name == "APPARATUS_SIGN_MACOS" or .name == "APPARATUS_SIGN_WINDOWS" or .name == "APPARATUS_WINDOWS_SIGNING_PROVIDER") | {name,value}]')
    config = {r["name"]: r["value"] for r in values}
    check(config == EXPECTED, "check signing provider and publication mode")
    rules = api("environments/signing", '{policy:.deployment_branch_policy,approvals:[.protection_rules[]|select(.type=="required_reviewers")|{self_review_prevented:.prevent_self_review,reviewers:(.reviewers|length)}]}')
    check(rules["policy"]["custom_branch_policies"] and any(r["reviewers"] for r in rules["approvals"]),
          "protected signing reviewer")
    rules["branches"] = api("environments/signing/deployment-branch-policies", "[.branch_policies[]|{name,type}]|sort_by(.name)")
    check({"name": "main", "type": "branch"} in rules["branches"], "protected main disabled")
    return {"configuration": config, "publish_mode": "unset", "signing": rules}


def source(candidate):
    check(re.fullmatch("[a-f0-9]{40}", candidate), "full candidate SHA required")
    check(git("ls-remote", "--refs", "origin", "refs/heads/main").split()[0] == candidate,
          "main moved")
    check(git("rev-parse", "HEAD") == candidate, "select the candidate checkout")
    check(not git("status", "--porcelain", "--untracked-files=no"), "tracked changes")
    inputs = json.loads((RC / "source-inputs.json").read_text())
    source = json.loads((RC / "source-changes.json").read_text())
    combined = {**inputs, **source["release_inputs"]}
    check(all(sha(Path(p).read_bytes()) == h for p, h in combined.items()), "source input drift")
    diff = git("diff", "--name-only", source["tested_sha"], candidate).splitlines()
    check(diff and all(p.startswith(("docs/certification/", "docs/plan/")) for p in diff),
          "candidate contains changes outside qualification documentation")
    check(re.search(r'(?m)^version = "0\.0\.4"$', Path("packages/apparatus-core/pyproject.toml").read_text()),
          "candidate version")
    check(Path("CHANGELOG.md").read_text().count("\n## v0.0.4\n") == 1, "release notes")
    info = api("actions/workflows/release.yml", "{id,name,path,state}")
    check(info["state"] == "active" and info["path"] == WORKFLOW, "workflow identity")
    wf = Path(WORKFLOW).read_text()
    check('dry_run = event == "workflow_dispatch" or' in wf and
          wf.count("needs.build.outputs.dry_run == 'false'") == 2 and
          "inputs.acceptance_run_id == ''" in wf, "manual dry-run safeguards")
    checks = api("actions/workflows/ci.yml/runs?event=push&head_sha=" + candidate,
                 "[.workflow_runs[]|{id,head_sha,conclusion,html_url}]")
    check(checks and checks[0]["head_sha"] == candidate and checks[0]["conclusion"] == "success",
          "candidate push CI")
    return {"candidate": candidate, "tested": source["tested_sha"], "tree": git("rev-parse", "HEAD^{tree}"),
            "release_input_count": len(combined), "core_input_count": len(inputs),
            "docs_only_after_tested_revision": True, "workflow": info,
            "workflow_sha256": sha(Path(WORKFLOW).read_bytes()), "ci": checks[0]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidate", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--before", type=Path)
    args = p.parse_args()
    check(not args.output.exists(), "fresh output required")
    data = {"observed": datetime.now(timezone.utc).isoformat(), "inventory": public(),
            "controls": switches(), "source": source(args.candidate)}
    if args.before:
        before = json.loads(args.before.read_text())
        for key in ("inventory", "controls", "source"):
            check(before[key] == data[key], f"{key} differs after rehearsal")
    args.output.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print("Verified candidate, signing controls and public inventory", data["source"]["candidate"])


if __name__ == "__main__":
    main()
