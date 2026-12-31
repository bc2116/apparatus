# PR-82 - Verify the signed 0.0.4 rehearsal

Use the [runbook](../release-runbook.md) and [previous rehearsal
method](PR-74-signed-rehearsal.md) on PR-81's verified merge commit. Check
main, version, release notes, protected signing rules and public inventories.
Dispatch Release manually on main with the acceptance input empty. Verify
the exact source, event, selected signing jobs and dry-run behavior before
the signing gate. Leave publication mode unset. Never create a release tag.

Capture the run, attempts, seven file hashes, bundle, build tools, actual
Windows signature and timestamp, Mac signature, notarization and staple.
Match signed uploads to the assembled installers. Confirm PyPI and GitHub
publication jobs were skipped and neither public inventory changed.
Record evidence in `docs/certification/evidence/release-rehearsal-0.0.4/`
with an offline check and `docs/certification/release-rehearsal-0.0.4.md`.
Keep installation of the published package a separate future check.

Require independent verification, the full suite, CI and a documentation-only
merge. Preserve the earlier candidate commit. If a gate blocks, retain the
specific run and pending action. Hold all publication for separate approval.
