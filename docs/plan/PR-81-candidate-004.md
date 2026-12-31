# PR-81 - Qualify the 0.0.4 core candidate

After PR-80, use the [release runbook](../release-runbook.md) and
[prior candidate method](PR-73-release-candidate.md). Compare the public
0.0.3 baseline to retained release inputs. Recheck tags, releases and PyPI
for collisions. Version only the core, its runtime and lock entry, and the
matching changelog section. Preserve module versions.

Record the hashes of the source inputs, wheel, source archive and payload
under `docs/certification/evidence/release-candidate-0.0.4/`. Add a checkable
manifest and `docs/certification/release-candidate-0.0.4.md`. Verify ordinary
and normalized build contents and clean external installation. Exercise
both aliases, fresh setup, repair, adoption, upgrade from 0.0.3, custom and
bound projects, Skills, recall, coverage, resume, Memory, no-save, recovery
and both local tool modes. Capture actual two-chat evidence per available
AI app variant with the installed build. Record the tool path taken and
precise limitations. Narrow unsupported claims. Preserve failed observations.

Run the full suite, review independently and require passing CI. Verify
merged source parity and nominate the exact merge commit for rehearsal.
No signing, publication or tag creation in this slice.
