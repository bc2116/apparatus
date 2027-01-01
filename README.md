# Apparatus

**Pre-alpha. Development is ongoing.**

**Help your AI app remember, find sources, and finish work in your projects.**

Apparatus adds portable files and a small toolchain to your workspace: goals,
Memory, a source Library, reusable Skills, snapshots, and backup. Your AI app
does the work. Apparatus does not wrap it or call model APIs.

The approved direction is task-first: finish and save real work in its project,
retain useful context, and offer reuse when it helps. A simple installer and
assistant-guided adoption of existing folders are both part of that direction.
Core needs only file reading, file writing, and approved commands; native AI
app features are optional enhancements.

## Status

The existing implementation includes Memory, local Library
extraction/search/citations, snapshots, backup, profiles, seven portable Skills,
and packaging machinery. The sharing gate has been removed. Fresh setup creates
a shared work area; `apparatus init WORKAREA --adopt` enrolls an existing folder
while preserving project files and custom instructions. The [setup scripts](installer/README.md)
use the selected work area directly, defaulting to `~/Projects` or `C:\Projects`.
Existing nonempty roots need explicit adoption; every rerun delegates repair to
core init. macOS package users use the flat script for custom roots/adoption.
Finished work stays in
its project. Welcome starts the actual request with useful defaults and only missing essential
questions; checklist and weekly reviews run only when requested.

People, Facts and Decisions support [correction, outdated status, and forgetting](docs/spec/memory.md).
`apparatus memory recall WORKSPACE QUERY` returns current Memory with sources.
Forgetting clears record content, with a filename marker to prevent automatic
re-seeding; it does not erase historical copies. [Task Memory controls](docs/spec/task-retention.md)
let a request opt out of new Memory and automatic capture while requested work
files remain available. Live task choices survive snapshot restore.

An enrolled [work area](docs/spec/workspace.md) keeps one Library, goals and Memory
beside existing project folders. `apparatus project bind PROJECT --workspace WORKAREA`
adds a relative link and instruction pointer, preserving project instructions.
Commands then use that explicit area's context. Moving a linked project requires
an explicit rebind; Apparatus never guesses another area.

The [local Library catalog](docs/spec/library-sources.md) can reference selected
project files in place. Add registers and extracts one original; existing files
under `Library/` remain compatible. Search and recall cite original paths and
report partial coverage when selected sources have changed or become unavailable.

[Managed recovery](docs/spec/managed-recovery.md) snapshots and backs up declared
Apparatus records and settings, excluding project files and Library originals.
It leaves root and project Git repositories untouched. Unconverted workspaces keep
their legacy recovery behavior until explicit adoption.

The seven built-in [Skills](docs/spec/skills.md) have one editable body each under
`.agents/skills/`. Init migrates recognized older procedures to small pointers
and preserves valid custom Skills. With the **0.0.4 candidate**, `init` (work area),
`render` (one target) and `project bind` (one project) also
generate deterministic native Skill pointer adapters (under `.claude/skills/` in
work areas, and under `.agents/skills/` and `.claude/skills/` in bound projects)
that point back to each canonical `.agents/skills/NAME/SKILL.md` body without
copying instructions or touching unrecognized files. Plain file reading through
the work-area link remains the portable fallback across all AI apps.

Economizer supplies bounded native delegation and model/effort guidance;
humanizer provides a selective prose pass. Both preserve task authority and
Memory controls. These instructions do not establish measured savings or prose
quality, and unsupported native controls remain unavailable.

After useful repetition, the assistant can offer an editable learned Skill draft.
The user reviews it once before adoption; no-save tasks do not capture drafts.
Adopted bodies stay editable and are covered by managed recovery through their
explicit ownership records. Drafts remain inactive and outside that coverage.

After an explicit Library addition, the assistant can write a small grounded
[card](docs/spec/library-cards.md) from that original’s available extraction.
Finished work may receive one brief optional addition offer; no-save suppresses
these offers and card capture. Card freshness is checked against current evidence.

The [approved design](docs/design/design-brief.md) keeps native discovery
optional. A previous two-chat check passed for Cursor IDE with Luna,
Codex CLI with Terra, and Claude Code CLI with Sonnet. The
[dated support matrix](docs/certification/matrix.md) records exact versions,
settings, preserved failures and variant limits; these results are not broad
support certification or evidence for untested desktop/CLI variants.

[Version 0.0.3](https://github.com/bc2116/apparatus/releases/tag/v0.0.3) is public
with signed Windows and signed, notarized macOS installers. Actual installation
and repair passed on hosted Windows x64 and Mac ARM64. The release includes
verified Memory saves, a read-only resume brief and backup improvements.
The 0.0.4 candidate adds native Skill pointers and the optional local tool
server. Public 0.0.3 supports the file workflow. Run `apparatus --version`
before using the new commands. If the command is missing, see
[find the installed command](installer/README.md#find-the-installed-command).
For a project linked before upgrading, see
[refresh one linked project](installer/README.md#refresh-one-linked-project).

The [delivery record](docs/certification/release-delivery-0.0.3.md) verifies public
file hashes and records the Mac acceptance retry. The
[matrix](docs/certification/matrix.md) distinguishes native installer acceptance
from the dated app observations and remaining coverage limits. Start with the short
[Codex](docs/quickstarts/codex.md), [Claude Code](docs/quickstarts/claude-code.md),
or [Cursor](docs/quickstarts/cursor.md) guide.

Read the [decisions](docs/adr/ADR-0006-lean-workspace-and-skills.md),
[local tool server decision](docs/adr/ADR-0008-optional-local-tool-server.md),
[refactor sequence](docs/plan/rework-sequence.md), and
[development status](docs/plan/README.md). On the development branch,
`apparatus mcp serve WORKAREA` provides an optional read-only local MCP stdio
tool server (`library_recall`, `memory_recall`, and `resume_brief`), with
opt-in `--memory-saves` adding explicit `task_*` and `memory_save_*` tools.
[Earlier Codex CLI observations](docs/notes/pr-78-verification.md) distinguish
saving with the CLI from recalling through a tool in a fresh chat.

## Optional Mailbox Survey module

[Mailbox Survey](packages/apparatus-mailbox-survey/README.md) is a separate
development package with a portable Skill, synthetic sample and read-only
category-report validator. It helps the assistant propose useful categories
with evidence and coverage limits. It does not acquire messages, call models,
change mailboxes. With its optional lifecycle dependency, explicit commands
inspect deployment and create missing Skill assets in an enrolled work area.
Any edited asset is preserved and blocks repair until its conflict is resolved.
Status also reports exact matches to accepted source versions, including a
complete match only when both assets match the same version. These matches do
not establish an installed-version record; older differing assets still block
repair. Update and removal remain
in the [module sequence](docs/plan/module-sequence.md); the core installer and
seven built-in Skills are unchanged. No new package release is claimed.

## Repository layout

| Path | Purpose |
|---|---|
| `packages/apparatus-core/` | CLI, file validation, Memory, Library, recovery, and embedded payload |
| `packages/apparatus-mailbox-survey/` | Optional Mailbox Survey prototype and report validator |
| `starter/` | Canonical workspace payload and current profile overlays |
| `conformance/` | Fixtures and tests pinning implemented behavior |
| `docs/` | Design, ADRs, implementation specs, and focused PR plans |
| `installer/` | Platform bootstrap and installer machinery |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). [AGENTS.md](AGENTS.md) is canonical
for AI contributors; app-specific instruction files point to it.

## License

Apache-2.0 — see [LICENSE](LICENSE). The name and marks are covered separately
by [TRADEMARKS.md](TRADEMARKS.md).
