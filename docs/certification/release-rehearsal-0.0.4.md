# Core 0.0.4 rehearsal blocked at macOS notarization

**The rehearsal is incomplete. Publication is on hold.** On 2026-12-31
Pacific time (2027-01-01 UTC), Windows signing passed. Apple returned
HTTP 403 for a missing or expired agreement. No signed macOS upload,
assembled release bundle or final checksum file was produced.
[0.0.3](release-delivery-0.0.3.md) remains the public version.

## Source and approval

The qualified candidate is **[`7dac2245ce769739a68605e242c6a2eb4b429655`](https://github.com/bc2116/apparatus/commit/7dac2245ce769739a68605e242c6a2eb4b429655)**.
This is the immutable merge of [PR #86](https://github.com/bc2116/apparatus/pull/86).
Use this revision for any separately approved release. Preserve this commit when recording evidence or retrying the run.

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
- [Release run 53067617254](https://github.com/bc2116/apparatus/actions/runs/53067617254),
  attempt 1, ran by manual dispatch on main with an empty acceptance input.
  Before signing, all three build archives matched their GitHub digests.
  The six release inputs included the two matching bootstrap scripts and
  exact dry-run notes. Only the protected `signing` environment was approved.
  [Job and step results](evidence/release-rehearsal-0.0.4/attempt-1.json) record
  both selected signing jobs, the alternate Windows provider and downstream
  publication decisions.

## What the first attempt established

All [four archive downloads](evidence/release-rehearsal-0.0.4/archives-1.json)
matched the recorded workflow, revision and digests. The following table
identifies which bytes were available. The final assembly job was skipped.

| File | Evidence |
|---|---|
| `apparatus_core-0.0.4-py3-none-any.whl` | Matched the candidate wheel. |
| `apparatus_core-0.0.4.tar.gz` | Matched the candidate source archive. |
| `apparatus-payload-0.0.4.zip` | Matched the candidate payload. |
| `bootstrap-apparatus.ps1` | Matched the frozen Windows script. |
| `bootstrap-apparatus.sh` | Matched the frozen macOS script. |
| `apparatus-installer.exe` | The signed upload passed Windows verification and the embedded bootstrap dry run. |
| `apparatus-installer.pkg` | Only the unsigned build was uploaded. The Mac job reported writing a signed package before the Apple error. |

[Windows signing](https://github.com/bc2116/apparatus/actions/runs/53067617254/job/164327713567)
completed with `signtool verify /pa /tw`, valid Authenticode status, the
configured publisher identity, code-signing usage, and current signer and
timestamp certificates. The [downloaded executable](evidence/release-rehearsal-0.0.4/windows-timestamp-1.json)
had SHA-256 `e4abd7a4c2af3d01351a18af0714a0c4da89a56367f4849761f1d53cb212ed3b`.
Its RFC 3161 SHA-256 imprint matched the embedded signature. The timestamp
fell within the signing step. Windows established trust in the signature.

The [Mac job](https://github.com/bc2116/apparatus/actions/runs/53067617254/job/164327540529)
failed during the notary operation. Apple reported an agreement problem
without identifying the specific agreement. There is no confirmed
notarization, staple, signed payload check or downloadable signed Mac package.
The [build observations](evidence/release-rehearsal-0.0.4/observations-1.json)
include the Inno Setup 7 32-bit banner, macOS 15.8.3 build 24H241, Mac
build tool hashes and runner images. The workflow pins Inno Setup 7.0.2.

The [before](evidence/release-rehearsal-0.0.4/before.json) and
[after](evidence/release-rehearsal-0.0.4/after-attempt-1.json) records agree.
Publication mode remained unset. The PyPI and GitHub Release jobs were skipped.
No 0.0.4 tag, PyPI version or GitHub Release appeared. Published-package
installation and repair remain a later step under the [runbook](../release-runbook.md).

## Resume

The Account Holder needs to check the [Apple Developer account](https://developer.apple.com/account/)
and resolve the agreement flagged for this team. Apple describes the
[Account Holder role](https://developer.apple.com/help/account/access/roles/).
Keep the candidate and this failed attempt intact.

After resolution, recheck the commit, signing policies, publication hold,
run state and artifact availability. Retry only the failed job and its
dependents on [the existing manual run](https://github.com/bc2116/apparatus/actions/runs/53067617254)
if those inputs remain available. Verify the signing environment, notarization,
staple, both signer uploads, all seven assembled checksums, release notes,
unchanged public inventories and the new attempt identity before marking
the rehearsal complete. Retain the first attempt separately. Publication
requires separate approval.

The [offline check](evidence/release-rehearsal-0.0.4/README.md) validates
the blocked state. A passing check means the evidence is consistent with
this failure.
