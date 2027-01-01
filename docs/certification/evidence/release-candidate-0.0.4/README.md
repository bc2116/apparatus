# Reproducing the installed 0.0.4 checks

Run from a clean checkout of the tested revision on a POSIX host with Git,
uv, Python 3.12, symlink support and internet access for package resolution.
Use the scripts from this evidence directory. They may live in a separate
checkout with the same product inputs. Use Python without optimization.
Use fresh external directories for every attempt. Source hashes, dependency
versions, names, timestamps and random task IDs belong to the captured run.
New executions produce their own observations.

## Build and inspect

Use an external scratch directory for `S`, the full versioned commit for
`SHA`, the matching checkout for `SOURCE` and the directory containing
these probes for `PROBES`. Set `PY` to a Python 3.12 executable. The
published 0.0.3 wheel and source archive belong under `$S/public003`.
Verify their SHA-256 digests against both published files listed in
`source-changes.json`. Run the following from `$SOURCE` with fresh paths.

```sh
"$PY" -B docs/certification/evidence/core-readiness-2026-10-12/run.py \
  --source-root "$SOURCE" --source-sha "$SHA" --run-dir "$S/install-final" \
  --evidence-dir "$S/evidence-final"
uv build --package apparatus-core --out-dir "$S/ordinary-final"
"$PY" -B tools/build_payload.py --out "$S/payload-final"
"$PY" -B "$PROBES/../release-candidate-0.0.3/extended.py" \
  --run-root "$S/install-final" --case-name extended-final \
  --output "$S/extended-final.json"
"$PY" -B "$PROBES/compare.py" --old "$S/public003" --packages "$S/ordinary-final" \
  --payload "$S/payload-final" --readiness "$S/install-final" \
  --evidence "$S/evidence-final" --run "$S/clean-install-final" \
  --output "$S/compare-final.json"
"$PY" -B "$PROBES/installed.py" --old "$S"/public003/*.whl \
  --wheel "$S"/ordinary-final/*.whl --dependencies "$S/install-final/dependency-wheels" \
  --run "$S/upgrade-1" --output "$S/upgrade-1.json"
```

The readiness runner normalizes wheel timestamps with
`SOURCE_DATE_EPOCH=315532800` and checks two builds. The ordinary recipe
builds its wheel from the source distribution. The comparison checks every
member plus a fresh ordinary-wheel install. `installed.py` upgrades the old
wheel using the same dependency files so the side-by-side question test
isolates core behavior. The original public dependency set may differ.
For the second upgrade, repeat the same command with `upgrade-2` as the run
directory and `upgrade-2.json` as the output. The captured checks matched
after accounting for one generated task ID in the command arguments.

## Optional AI app observations

These commands start live assistant sessions and can consume the operator's
plan. Use only with authorization, an available signed-in CLI and the new
synthetic fixture. Run sequentially. Supply full executable paths in
`CODEX` and `CLAUDE`. Do not point the scripts at a real work area.

```sh
"$PY" -B "$PROBES/native.py" --bin "$S/upgrade-1/venv/bin" --app codex \
  --root "$S/native-cod1" --output "$S/native-cod1.json" \
  --executable "$CODEX" --model gpt-6.2-sol
"$PY" -B "$PROBES/native.py" --bin "$S/upgrade-1/venv/bin" --app claude \
  --root "$S/native-cl2" --output "$S/native-cl2.json" \
  --executable "$CLAUDE" --model sonnet
"$PY" -B "$PROBES/directed.py" --bin "$S/upgrade-1/venv/bin" \
  --root "$S/direct-1" --output "$S/direct-1.json" \
  --executable "$CODEX" --model gpt-6.2-sol
```

`native.py` prepares a saving task and a no-save task, then starts two fresh
conversations. The research Skill is explicitly requested. Model and effort
flags are requests. A listed tool request is weaker evidence than a returned
status and a persisted file. Inspect the produced agendas, source links and
uncertainty by hand. The separate directed test explicitly requests tool
calls. It does not establish automatic selection. Cursor mode only prepares
a test project, prompts and initial inventory. An IDE check requires a live
session and separate review.

## Offline verification

Run `python3 -B docs/certification/evidence/release-candidate-0.0.4/verify_evidence.py`
in this Git checkout. It needs no AI app, package registry or network. Use the
candidate revision for comparison if the product has since changed.

`collect.py` is the capture recipe for this specific run. It consumed
`--scratch "$S" --label final` after matching a preliminary build to the
final build. The preliminary probe used the same inputs before the upgrade
PR merged. The candidate source was then replayed on main and rebuilt.
The app sessions used the preliminary ordinary wheel. Their file hash matches
the final one. This associates the chats with the wheel through the selected
environment and checked runtime files. The assistant apps do not attest to
their own package version. The collector also consumes the public inventory,
the repeat upgrade record and the retained incomplete Claude observation.
For a new investigation keep
new evidence separate and preserve any failed attempts. Capture only
synthetic outcomes and inspect them before sharing.

The manifest records the SHA-256 digest of every adjacent regular file
except itself. The original readiness outputs have separate digests.
Repeated inventories are reduced to counts, before and after digests, and
changed rows. The command list keeps normalized arguments, exit codes, and
output hashes. The four deliberate command refusals have their expected
statuses checked. No raw provider stream is included.
