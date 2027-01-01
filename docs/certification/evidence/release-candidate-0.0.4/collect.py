"""Collect bounded records from the unchanged readiness and follow-up probes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(p):
    return digest(p.read_bytes())


def read(p):
    return json.loads(p.read_text())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def write(name, obj):
    path = HERE / name
    data = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    # Reject absolute POSIX paths and Windows drive roots in strings.
    assert not re.search(r"""(?:^|[\s="'(\[])(?:/|[a-zA-Z]:[\\/])""", data), name
    assert not re.search(r"[\w.%-]+@[\w.-]+\.[a-zA-Z]{2,}", data), name
    assert not path.exists() or path.read_text() == data, "preserve earlier evidence"
    path.write_text(data, encoding="utf-8")


def summary(rows):
    return {"entries": len(rows), "sha256": digest(json.dumps(rows, sort_keys=True).encode())}


def compare(a, b):
    changed = sorted(name for name in a.keys() & b.keys() if a[name] != b[name])
    return {
        "before": summary(a), "after": summary(b),
        "added": {name: b[name] for name in sorted(b.keys() - a.keys())},
        "removed": sorted(a.keys() - b.keys()),
        "changed": {name: [a[name], b[name]] for name in changed},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("scratch", "label"):
        parser.add_argument("--" + key, required=True)
    args = parser.parse_args()
    run = Path(args.scratch).resolve()
    label = args.label
    base = run / ("evidence-" + label)
    result = read(base / "results.json")
    assert git("rev-parse", "HEAD") == result["source_sha"] and result["result"] == "pass"
    inputs = read(base / "source-inputs.json")
    assert all(sha(ROOT / k) == v for k, v in inputs.items())
    write("source-inputs.json", inputs)
    write("wheel-source-verification.json", read(base / "wheel-source-verification.json"))
    write("dependency-wheel-hashes.json", read(base / "dependency-wheel-hashes.json"))
    inventory = read(base / "installed-distributions.json")
    write("distributions.json", {k: {"version": v["version"], "files": summary(v["file_hashes"])}
                                 for k, v in inventory["distributions"].items()})
    logs = read(base / "commands.json")
    commands = []
    for raw in logs:
        row = {k: raw[k] for k in ("label", "argv", "cwd", "return_code")}
        for channel in ("stdout", "stderr"):
            row[channel + "_sha256"] = digest(raw[channel].encode())
        commands.append(row)
    write("commands.json", commands)
    inventories = {}
    for prefix in ("ap-repeat", "ap-repair", "apparatus-repeat", "apparatus-repair",
                   "backup-leaf-link", "backup-alias-inside", "backup-canonical", "backup-system-alias"):
        before, after = [read(base / f"{prefix}-{when}.json") for when in ("before", "after")]
        inventories[prefix] = compare(before, after)
    before = read(base / "no-save-before.json")
    inventories["no-save-refusal"] = compare(before, read(base / "no-save-after-refusal.json"))
    inventories["no-save-output"] = compare(before, read(base / "no-save-after-requested-note.json"))
    (HERE / "requested-note.md").write_bytes((base / "requested-note.md").read_bytes())
    write("inventory-deltas.json", inventories)
    # Include the summary of every raw input. Only the reduced inventory and
    # output digest records are published to avoid storing repetitive logs.
    write("readiness-inputs.json", {p.name: sha(p) for p in sorted(base.iterdir()) if p.is_file()})
    result.pop("manifest_state")
    write("results.json", result)
    packages = read(run / f"compare-{label}.json")
    assert packages["artifacts"] == read(run / "compare-pre.json")["artifacts"]
    assert packages["member_hashes"] == read(run / "compare-pre.json")["member_hashes"]
    if label == "final":
        assert read(base / "dependency-wheel-hashes.json") == read(
            run / "evidence-pre/dependency-wheel-hashes.json"
        )
    write("package-equivalence.json", packages)
    public = read(run / "baseline004.json")
    assert public["current"] == "0.0.3" and public["versions"]["0.0.3"] == packages["public"]
    assert not {"0.0.4", "v0.0.4"} & (set(public["tags"]) | set(public["releases"]) | set(public["versions"]))
    release = git("ls-files", "--", "installer/windows", "installer/macos", ".github/workflows/release.yml",
                  ".gitignore", "CHANGELOG.md", "packages/apparatus-mailbox-survey/pyproject.toml",
                  "tools/installer_acceptance/acceptance.py").splitlines()
    baseline = public["tags"]["v0.0.3"]
    assert baseline == git("rev-parse", "v0.0.3^{commit}")
    write("source-changes.json", {
        "tested_sha": result["source_sha"], "tree": git("rev-parse", "HEAD^{tree}"),
        "public_sha": baseline, "public_003": packages["public"], "candidate_unused": True,
        "checked_public_version": public["current"], "artifacts": packages["artifacts"],
        "release_inputs": {p: sha(ROOT / p) for p in release},
        "changed_from_003": git("diff", "--name-only", baseline, "HEAD", "--", *release,
                                "packages/apparatus-core/src", "packages/apparatus-core/pyproject.toml",
                                "tools/build_payload.py", "uv.lock", "starter").splitlines(),
    })
    for source, name in [
        ("extended-" + label, "extended"), ("upgrade-1", "installed"),
        ("native-cod1", "codex"), ("native-cl1-failure", "claude-incomplete"),
        ("native-cl2", "claude"), ("direct-1", "directed"),
    ]:
        data = read(run / (source + ".json"))
        if name == "extended":
            assert data["result"] == "pass"
        if name == "installed":
            assert data["ordinary_wheel"] == packages["artifacts"]["apparatus_core-0.0.4-py3-none-any.whl"]
            if label == "final":
                write("installed-repeat.json", read(run / "upgrade-2.json"))
        if name in {"codex", "claude", "directed"}:
            assert len(data["cases"]) == 2
            for number, case in enumerate(data["cases"]):
                if name != "directed":
                    path = run / source / "area/project" / ("readiness.md" if number == 0 else "followup.md")
                    assert path.stat().st_size <= 8192 and sha(path) == case["deliverable_hash"]
                    assert case["deliverable"].encode() == path.read_bytes()
                assert len(case.get("facts", case.get("saved"))) == 1
                for filename, expected in case.get("facts", case.get("saved")).items():
                    assert re.fullmatch(r"[a-z0-9-]+\.md", filename)
                    assert sha(run / source / "area/Memory/Facts" / filename) == expected
            data["ordinary_wheel"] = packages["artifacts"]["apparatus_core-0.0.4-py3-none-any.whl"]
            data["identity_basis"] = "Same upgrade environment at launch, runtime hashes verified at capture"
        write(name + ".json", data)
    for target in ("upgrade-1", "install-" + label, "clean-install-" + label):
        site, = (run / target / "venv/lib").glob("python*/site-packages")
        runtime = read(HERE / "wheel-source-verification.json")
        assert all(sha(site / member) == value for member, value in runtime.items())
    print("Matched three installed runtimes, public baseline, candidate builds and app receipts")


if __name__ == "__main__":
    main()
