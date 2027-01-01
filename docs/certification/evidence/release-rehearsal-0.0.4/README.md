# Rehearsal evidence for 0.0.4

From the repository root, with Python 3.12 or later, run the following.

```sh
python3 -B docs/certification/evidence/release-rehearsal-0.0.4/verify_evidence.py
```

Success verifies the retained **failure** of attempt 1. It does not certify
a signed bundle. The check compares input hashes, candidate and merge
records, job results, the Windows timestamp, archive member digests,
publication inventories and the adjacent file manifest. The manifest
excludes itself. Run this check with the candidate's product inputs intact.

## Method

The [candidate build](../release-candidate-0.0.4/README.md) was repeated
at the merge commit with fresh directories. The merge record retains the
expected and observed command statuses, build hashes and input counts.

`observe.py` compared the candidate on main, green push CI, protected
signing controls and public inventories before and after the manual run.
`blocked.py` observed the first attempt on GitHub and verified each available
archive digest. It requires the four original uploads, the attempt's logs,
the exact workflow checkout, GitHub CLI access and a fresh external output
directory. Reruns can change the available artifact list. The stored
observations are specific to the time of capture.

`capture.py` and `signatures.py` provide shared file, step and log readers.
Their success paths require a complete signed run. This blocked capture
used only selected output from the hosted logs. It retained no raw logs,
certificate subjects or installer binaries. `timestamp.py` used objdump
and OpenSSL to read the Windows signature timestamp without running the
installer. The time of the embedded signature was checked against the
recorded signing step. The hosted Windows job checked publisher trust.

No script here dispatches a workflow, approves a gate, signs an installer
or publishes a release.
