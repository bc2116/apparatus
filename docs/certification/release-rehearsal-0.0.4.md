# Signed core 0.0.4 rehearsal

**Publication is on hold.** The signed rehearsal passed on 2026-12-31
Pacific time (2027-01-01 UTC). The existing [0.0.3 release](release-delivery-0.0.3.md)
remains current. The Windows and macOS installer wrappers have signatures.
All seven distributables have verified SHA-256 digests.

## Source and approval

The qualified candidate is **[`7dac2245ce769739a68605e242c6a2eb4b429655`](https://github.com/bc2116/apparatus/commit/7dac2245ce769739a68605e242c6a2eb4b429655)**.
This is the immutable merge of [PR #86](https://github.com/bc2116/apparatus/pull/86).
Use this revision for any separately approved release. The commit recording
this rehearsal changes only documentation and must keep that source identity.

- The [installed candidate](release-candidate-0.0.4.md) identifies the
  versioned source and validation scope. All 11 checks passed for reviewed
  head `8f646a71b4438ae698c0559751eeeb0546e0ba51`. Its tree matched the merge.
  [Push CI](https://github.com/bc2116/apparatus/actions/runs/53064525715) passed on that merge.
- The [merge check](evidence/release-rehearsal-0.0.4/candidate-merge.json)
  matched all 271 source and 12 additional release inputs. The 29 paths
  added or changed after the versioned source were confined to qualification
  records and the plan. Rebuilding the merge reproduced the three ordinary
  artifacts, normalized wheel and installed versions. The 49 readiness commands
  and 12 extended commands reproduced their expected exit statuses. The fresh
  no-save check left 521 entries unchanged after a refused write. A requested
  note added just that file and changed only the parent directory metadata.
- [Release run 53067617254](https://github.com/bc2116/apparatus/actions/runs/53067617254)
  started by manual dispatch on main with an empty acceptance input.
  Before signing, all three build archives matched their GitHub digests.
  The six release inputs included the two matching bootstrap scripts and
  exact dry-run notes. Only the protected `signing` environment was approved.
  The final [job and step results](evidence/release-rehearsal-0.0.4/run.json) record
  both successful signers, the skipped alternate Windows signer and the
  skipped publication jobs.

## Signing attempts

The Mac signer wrote a package on [attempt 1](evidence/release-rehearsal-0.0.4/attempt-1.json)
and [attempt 2](evidence/release-rehearsal-0.0.4/attempt-2.json). Apple returned
HTTP 403 for a missing or expired agreement. Neither a
signed Mac upload nor a final bundle was produced in those attempts.
The [original four uploads](evidence/release-rehearsal-0.0.4/archives-1.json)
remained available. Each retry kept their identifiers, hashes and source.

[Attempt 3](https://github.com/bc2116/apparatus/actions/runs/53067617254/job/164378565103) completed Mac signing
and notarization. GitHub carried forward the original builds and the
[successful Windows job](https://github.com/bc2116/apparatus/actions/runs/53067617254/job/164327713567).
The retry allowed final assembly to run on the same commit. The offline
check compares job times and steps to the first attempt and checks the
downloaded Windows timestamp against the [first inspection](evidence/release-rehearsal-0.0.4/windows-timestamp-1.json).

## Files and signatures

The [six archives](evidence/release-rehearsal-0.0.4/artifacts.json) matched
their GitHub download digests, workflow run and commit. The final
[rehearsal archive](https://github.com/bc2116/apparatus/actions/runs/53067617254/artifacts/18379391861)
contained exactly the seven files below plus the
[unpublished notes](evidence/release-rehearsal-0.0.4/release-notes.md) and
[SHA256SUMS](evidence/release-rehearsal-0.0.4/SHA256SUMS). The
[verification record](evidence/release-rehearsal-0.0.4/verification.json)
lists the hashes. Both signed uploads replaced the unsigned wrappers.

| File | Verification |
|---|---|
| `apparatus-installer.exe` | Identical to the Azure signing output. Authenticode and timestamp checks passed. |
| `apparatus-installer.pkg` | Identical to the notarized and stapled signing output. |
| `apparatus_core-0.0.4-py3-none-any.whl` | Exact ordinary build hash and all 88 wheel member hashes. |
| `apparatus_core-0.0.4.tar.gz` | Exact source distribution hash and all 94 member hashes. |
| `apparatus-payload-0.0.4.zip` | Exact candidate archive hash. |
| `bootstrap-apparatus.ps1` | Identical to the Windows source script. |
| `bootstrap-apparatus.sh` | Identical to the macOS source script. |

**Windows.** The [hosted checks](evidence/release-rehearsal-0.0.4/signatures.json)
included `signtool verify /pa /tw`, valid Authenticode status, the configured
publisher identity, code-signing usage and current signer and timestamp
certificates. The signed installer's dry run checked the embedded bootstrap
hash and ran the bootstrap in dry-run mode. A separate
[local inspection](evidence/release-rehearsal-0.0.4/local-windows-timestamp.json)
matched the RFC 3161 SHA-256 imprint to the embedded signature and placed
its timestamp within the signing step. Windows performed the trust check.

**macOS.** Apple returned **Accepted**. Signing, stapling, ticket validation
and post-sign payload checks passed on the hosted machine. The
[downloaded package](evidence/release-rehearsal-0.0.4/local-macos.json)
also passed local `pkgutil` signature and Developer ID Installer checks,
Gatekeeper assessment as Notarized Developer ID, `stapler validate`, and
payload and launcher verification without installation.

The signing record retains the pinned Inno Setup 7.0.2 download hash and
compiler banner, macOS 15.8.3 build 24H241, `pkgbuild` and `productbuild`
hashes and the runner images. The workflow did not report individual
versions of signtool, productsign, notarytool or stapler.

## Publication and limits

The [before](evidence/release-rehearsal-0.0.4/before.json) and
[after](evidence/release-rehearsal-0.0.4/after.json) observations matched.
The publishing variable stayed unset. Both publication jobs were skipped.
There was no 0.0.4 tag, GitHub Release or PyPI version. No site change was
part of this rehearsal.

The wrappers resolve the published package. Native installation and repair
of 0.0.4 therefore remain a separate acceptance step after authorized PyPI
publication. The [runbook](../release-runbook.md) requires passing those
checks on the tagged run's signed bytes before approving the GitHub Release.
This core rehearsal does not extend the candidate’s app coverage.

The [reproduction guide](evidence/release-rehearsal-0.0.4/README.md)
describes the online observations and offline checks. Run the offline
checker from the repository root.

```sh
python3 -B docs/certification/evidence/release-rehearsal-0.0.4/verify_evidence.py
```
