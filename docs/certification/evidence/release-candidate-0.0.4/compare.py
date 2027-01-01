"""Compare a published baseline, candidate archives and an isolated ordinary install."""
import argparse
from email import message_from_bytes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def members(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert len(names) == len(set(names))
        assert all(not p.startswith("/") and ".." not in Path(p).parts for p in names)
        return {name: sha(z.read(name)) for name in names if not name.endswith("/")}


def sdist_members(path):
    version = path.name.removeprefix("apparatus_core-").removesuffix(".tar.gz")
    prefix = f"apparatus_core-{version}/"
    files = {}
    with tarfile.open(path) as z:
        for member in z:
            assert member.name.startswith(prefix) and member.isfile()
            rel = member.name.removeprefix(prefix)
            assert rel not in files and not rel.startswith("/") and ".." not in Path(rel).parts
            data = z.extractfile(member).read()
            if rel == "PKG-INFO":
                assert message_from_bytes(data)["Version"] == version
            files[rel] = sha(data)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old", "packages", "payload", "readiness", "evidence", "run", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[4]
    out, root = args.output.resolve(), args.run.resolve()
    assert not out.exists() and not root.exists() and repo not in root.parents
    src = repo / "packages/apparatus-core"
    external, venv = root / "external", root / "venv"
    external.mkdir(parents=True)
    a, = args.packages.resolve().glob("*.whl")
    s, = args.packages.resolve().glob("*.tar.gz")
    p, = args.payload.resolve().glob("*.zip")
    prior, = args.old.resolve().glob("*.tar.gz")
    old, = args.old.resolve().glob("*.whl")
    normal, = (args.readiness / "wheel-build-1").glob("*.whl")
    results = json.loads((args.evidence / "results.json").read_text())
    assert results["result"] == "pass"
    assert a.name == normal.name == "apparatus_core-0.0.4-py3-none-any.whl"
    assert s.name == "apparatus_core-0.0.4.tar.gz" and p.name == "apparatus-payload-0.0.4.zip"
    assert digest(normal) == results["wheel"]["sha256"]
    assert digest(p) == results["payload"]["sha256"]
    ordinary = members(a)
    assert ordinary == members(normal)
    release_src, baseline_src = sdist_members(s), sdist_members(prior)
    assert {n.removeprefix("src/"): h for n, h in release_src.items()
            if n.startswith("src/")} == {n: h for n, h in ordinary.items() if n.startswith("apparatus_core/")}
    extra = {}
    for name, value in release_src.items():
        if name == "PKG-INFO":
            continue
        target = repo / name if name == ".gitignore" else src / name
        assert digest(target) == value, name
        if not name.startswith("src/") and name != "pyproject.toml":
            assert baseline_src[name] == value, name
            extra[name] = value
    # Fresh environment, local wheels only, from a directory outside the checkout.
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(APPARATUS_HOME=str(root / "home"), PYTHONDONTWRITEBYTECODE="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", UV_NO_CONFIG="1")

    def cli(*argv):
        return subprocess.run(argv, cwd=external, env=env, check=True, text=True,
                              capture_output=True, timeout=180).stdout.strip()

    python = venv / "bin/python"
    cli("uv", "venv", "--python", sys.executable, venv)
    cli("uv", "pip", "install", "--python", python, "--no-index", "--find-links",
        args.readiness.resolve() / "dependency-wheels", a)
    dist = json.loads(cli(python, "-I", "-B", "-c", """
from pathlib import Path
from importlib.metadata import version
import sys
import json
import apparatus_core
assert Path(apparatus_core.__file__).resolve().is_relative_to(Path(sys.prefix))
print(json.dumps([version('apparatus-core'), apparatus_core.__version__, version('pypdf')]))
"""))
    aliases = {name: cli(venv / "bin" / name, "--version") for name in ("ap", "apparatus")}
    assert dist[:2] + list(aliases.values()) == ["0.0.4"] * 4
    area = root / "new-area"
    cli(venv / "bin/apparatus", "init", area)
    cli(venv / "bin/ap", "check", area)
    assert (area / "System/workspace.yaml").is_file()
    data = {
        "source_sha": results["source_sha"],
        "artifacts": {f.name: digest(f) for f in (a, s, p)},
        "public": {f.name: digest(f) for f in (old, prior)},
        "member_hashes": ordinary,
        "normalized_wheel": digest(normal),
        "members_identical": True,
        "sdist_members": release_src,
        "unchanged_extras_including_readme": extra,
        "installed": {"distribution": dist[0], "runtime": dist[1], "aliases": aliases,
                      "pypdf": dist[2], "fresh_init_and_check": True},
    }
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print("Compared", len(ordinary), "wheel members and", len(release_src), "sdist files")


if __name__ == "__main__":
    main()
