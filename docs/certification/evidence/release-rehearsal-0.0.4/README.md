# Rechecking the 0.0.4 rehearsal

Run the offline checker from the top of a Git checkout with the candidate
inputs and this record. Use Python 3.12 or later and a clean source tree.

```sh
python3 -B docs/certification/evidence/release-rehearsal-0.0.4/verify_evidence.py
```

The checker validates the adjacent file manifest, reviewed inputs, captured
attempts and steps, signing observations, archive member hashes, checksums and
publication inventories. It runs the installed candidate's offline checker
too. A later release may change product files. Use the rehearsal evidence
commit or a checkout with identical inputs to check these records.

## Original capture order

The following describes observation of one manual run. The scripts cannot
dispatch a workflow, authorize signing or publish. The read-only online
checks require access to the repository through the GitHub CLI. Use an
empty external directory for `OUT` and the absolute path to this directory
for `PROBES`. Use the pinned candidate as the working checkout, with
`CANDIDATE` set to its full commit ID. Use the recorded run number for
`RUN`. Keep the existing records intact.

The [merge record](candidate-merge.json) compares the reviewed head and
remote merge tree. The [candidate build recipe](../release-candidate-0.0.4/README.md)
was repeated with the merge commit, new directories and matching labels.
The offline check compares the captured 49 command outcomes and 12 extended
outcomes against the qualification run. Raw inventories and command output
stay outside this directory.

1. Before the manual run, `observe.py` verified the candidate on main,
   successful push CI, signing configuration and public inventories. After
   the run it compared them again. Both checks require main to still point
   to the candidate. Those observations have a limited time window.
2. After the first failure, `blocked.py` verified the four available uploads,
   the signing results and the reason assembly was skipped. After the second
   failure, `retry.py` checked the Mac job and the retained uploads.
   Each attempt has a separate comparison against the original observations.
   A retry can replace approval history and change the available uploads,
   so the earlier captures depend on when they were made.
3. While the workflow artifacts and logs were available, `capture.py`
   verified the run, signing approvals, jobs and uploaded bytes. It wrote
   the downloaded archives and seven files to the separate downloads directory.
4. On macOS, `signatures.py` selected specific verifications from hosted
   job output, excluding command echoes. Attempt 1 supplied the builds and
   Windows signing logs. Attempt 3 supplied the Mac signing log. The reader
   limits combined logs to the recorded seconds of each step.
   The local checks inspected the downloaded package without installation.
   `timestamp.py` used `objdump` and OpenSSL to read the RFC 3161 timestamp
   and match its imprint to the executable's signature. It depends on the single-signer layout of
   this build and the recorded tools. Windows established publisher trust.
   The script records local Mac check results before requiring success.

```sh
python3 -B "$PROBES/observe.py" --candidate "$CANDIDATE" --output "$OUT/before.json"
# The authorized manual rehearsal completed between these two observations.
python3 -B "$PROBES/observe.py" --candidate "$CANDIDATE" --before "$OUT/before.json" \
  --output "$OUT/after.json"
python3 -B "$PROBES/capture.py" --run "$RUN" --before "$OUT/before.json" \
  --downloads "$OUT/signed" --output "$OUT/captured"
python3 -B "$PROBES/signatures.py" --output "$OUT/captured" \
  --package "$OUT/signed/apparatus-installer.pkg"
```

The retained capture omits executable binaries, raw workflow logs,
certificate subjects, account details and machine paths. The manifest
covers every neighboring regular file except itself. The offline check
cannot redownload expired archives, establish live certificate status,
replay the signed run or prove native installation and repair.
