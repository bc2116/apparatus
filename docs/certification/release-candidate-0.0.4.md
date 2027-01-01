# Core 0.0.4 installed candidate

This record covers the installed package tested on 2026-12-31 (Pacific time).
[0.0.3](release-delivery-0.0.3.md) remains the public release at qualification.
The [rehearsal plan](../plan/PR-82-signed-rehearsal-004.md) requires the
**merge commit of this PR** on main and a fresh source parity check. A later
receipt commit must keep that candidate identity.

## Inputs and reproducibility

The versioned input commit is `c8e5d82c8f9fae32c51a4c280b77c9d4ab00eb0f`.
The [source record](evidence/release-candidate-0.0.4/source-changes.json)
compares it with the 0.0.3 tag at `5890838696157a9139d91903f029b7114f1412b5`.
GitHub tags, GitHub releases and PyPI had no 0.0.4 entry. The public wheel
and source archive matched the published digests on both services. Check
again before authorizing distribution.

Since 0.0.3 the core gained optional Skill pointers, a local tool server,
explicit task and Memory tools, a bounded question retry, and upgrade
guidance. The payload builder keeps generated pointers out of the files-only
archive. The PDF lock moved separately to 7.2.0. This version change affects
the core package, its runtime, lock entry and changelog. The repository and
Mailbox Survey versions remain unchanged. Release workflow and installer
code are unchanged from the tagged baseline.

| Build | SHA-256 |
|---|---|
| Ordinary wheel | `56ac6ae24c950de3516afc05d9ea0e3442548a468366960ab9d90fc567dfcee8` |
| Ordinary source distribution | `a6baf6151f183fb2eaa1eaad61411e727c876a6e5e6b17e3c1ada86c57d47a26` |
| Normalized wheel | `4a67fc1e4b8382618200b7ead96c08a071f280a54628fef629098e1c3a9389c6` |
| Universal payload | `b2cf3e9be0dc5abed2ba1877240d33ca0492987787982b4f692d326c32eddcc6` |

The [archive comparison](evidence/release-candidate-0.0.4/package-equivalence.json)
checks all 88 wheel members, including metadata and RECORD. The ordinary
release recipe and normalized build differ in ZIP timestamps. Both normalized
wheel builds match exactly, as do both payload builds. All 84 runtime files
match the source and each isolated installation. All 94 source archive
members were checked. Hatchling also includes six historical test fixture
README files and a repository ignore file, unchanged from 0.0.3. These files
are absent from the wheel.

The [271 source hashes](evidence/release-candidate-0.0.4/source-inputs.json)
cover the core, tests, starter, payload builder, lock and workspace metadata.
The source record adds 12 inputs, including the changelog, installer code,
acceptance script and release workflow.
The isolated install used Python 3.12.4, uv 0.10.12 and pypdf 7.4.2 from
fresh resolution with a declared minimum of 6.19.0. The repository tests
used the locked 7.2.0. See [dependency wheel hashes](evidence/release-candidate-0.0.4/dependency-wheel-hashes.json).

## Installed checks

- [Core readiness](evidence/release-candidate-0.0.4/results.json) covered
  both aliases, fresh init, unchanged repeat and repair, a bound-project
  resume, saved Fact, Markdown and PDF evidence, a malformed PDF, backup
  destinations and no-save behavior. The rejected write left all 517
  entries unchanged. The requested note added one file and changed only its
  parent directory metadata. [Inventory differences](evidence/release-candidate-0.0.4/inventory-deltas.json)
  retain the changed rows and full before and after inventory digests.
- [Extended checks](evidence/release-candidate-0.0.4/extended.json) verified
  explicit adoption with project and custom instructions preserved, Decision
  recall, managed restore with live task controls intact, and stale-source
  exclusion. The same runner used for 0.0.3 was executed unmodified.
- [Installed upgrade and tools](evidence/release-candidate-0.0.4/installed.json)
  upgraded the actual 0.0.3 wheel in place. The work-area ID and edited Skill
  survived. Stock Welcome updated. Existing linked projects stayed unchanged.
  Explicit render added seven pointers per AI app directory to one project.
  A repeat run preserved bytes and timestamps. Work-area repair respected
  removal, and a custom file survived a reported conflict.
  A [second upgrade](evidence/release-candidate-0.0.4/installed-repeat.json)
  on the rebuilt wheel matched all 47 command outcomes, saved record hashes and
  question results. One task ID in the command arguments differed.
- With the old wheel, three questions missed while all three keyword searches
  matched. Using that same cache, the three questions returned correct citations under
  0.0.4 in both CLI and local tools. Both interfaces abstained on all four negative controls.
  A changed source produced partial coverage and no stale citation. The
  original full-text search remains token based. Literal subject boundaries
  apply only to the disclosed retry. Answers still require reading the evidence.
- Default tool discovery exposed three read tools. Explicit opt-in exposed
  eight. All three Memory writers saved verified records. A fresh process
  recalled the Fact. After task opt-out, all three returned `not_saved`,
  with the work area and cache unchanged.

## Real AI app observations

The live conversations used synthetic tasks on macOS 27.4 ARM64 and the
upgraded ordinary wheel. Its bytes matched the candidate. The installation and
runtime hashes verified at capture link the sessions to the wheel. Each had
an explicit task ID and a separate second chat with no-save already selected.
Each app received the same workshop brief. The agenda needed to total 40 minutes for
ten participants, cite the Library constant, keep staffing and equipment open,
and save the requested printed-handouts Fact. The follow-up required evidence
from the actual record.

| Surface and settings | Observations |
|---|---|
| [Codex CLI 0.172.0](evidence/release-candidate-0.0.4/codex.json), requested GPT-6.2 Sol, medium | The chat used the CLI for recall and the save, then the resume and Memory commands in the new chat. The event output did not identify the serving model or effective effort. |
| [Claude Code CLI 2.1.356](evidence/release-candidate-0.0.4/claude.json), requested Sonnet, medium | The app reported `claude-sonnet-5-6`. The event stream shows requests for the Library and Fact tools and later resume, Memory recall and no-save. Tool requests alone do not prove which operation wrote a file. File hashes and citations confirm the outcomes. |
| Cursor IDE | The installed 3.37.9 bundle opened the synthetic project as Grok Build with Grok 4.7 Extra High. No chats were submitted to that agent. Cursor behavior remains unverified for this build. |
| Codex desktop and other variants | Outside this check. |

Both CLI agendas total 40 minutes. Each cites the constant 17 from
`Library/guide.txt` and preserves unknowns. Each second chat cited its
unchanged Fact, named printed handouts and produced two useful next steps.
The only new file was `project/followup.md` and the only metadata change was
to its parent. The inventory covers the work area and private application
cache. It excludes provider-side and app-owned session state.

The first Claude attempt created the two requested files. The recorder
then encountered a string where it expected a structured message. That
[incomplete attempt](evidence/release-candidate-0.0.4/claude-incomplete.json)
is excluded. After correcting the recorder, both chats ran on a fresh fixture.
No product code changed.

A separate [explicit Codex tool probe](evidence/release-candidate-0.0.4/directed.json)
requested the MCP route. The tool returned a grounded phrase retry, saved
a Fact and matched it. A fresh chat recalled it and attempted a no-save
write. That call returned `not_saved` with identical inventory digests.
This establishes the directed route separately from ordinary tool selection.

## Verification and limits

Run `python3 -B docs/certification/evidence/release-candidate-0.0.4/verify_evidence.py`
from the candidate checkout. This checks [retained records](evidence/release-candidate-0.0.4/),
input hashes, command outcomes, installed version, package and citation
consistency and the observed retention boundaries. The verifier does not
re-execute assistants. Reproduction steps are in the
[probe guide](evidence/release-candidate-0.0.4/README.md).

`uv run --frozen pytest -o addopts= -q` passed locally with 1,861 tests and
43 skips. Independent review and current-head CI precede the remote
merge. The rehearsal must verify the merged revision, signatures and final
artifacts. Native install and repair against the new published package
require a subsequent, separately authorized release. No broad app support,
module publication, installer acceptance or public release is claimed here.
