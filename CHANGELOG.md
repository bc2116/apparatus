<!--
Keep a section headed "## v<version>" for every released version. Add the
section in the same change as the version bump; the release pipeline uses it
for GitHub Release notes. Keep unreleased changes below until then.
-->

# Changelog

All notable changes to Apparatus are documented in this file.

## Unreleased

## v0.0.4

- Guide upgrades from 0.0.3 through an optional refresh of each linked
  project's Skill pointers. Update the original Welcome and research
  instructions while preserving edited copies.
- Retry a simple Library question once with its full subject phrase if
  the first query finds nothing. CLI and local tools disclose the retry
  and describe a miss as a result for this query.
- Generate deterministic regular UTF-8 native Skill pointer adapters under
  `.claude/skills/` in work areas and `.agents/skills/` and `.claude/skills/` in
  bound projects during `init`, `render`, and `project bind`, with
  `--remove-skill-adapters` cleanup, conflict preservation, and
  `skill-adapter-*` checks when owned adapters exist.
- Add `apparatus mcp serve WORKAREA`, an optional local MCP stdio tool
  server with read-only defaults and no new dependencies (`2025-11-25`) exposing `library_recall`,
  `memory_recall`, and `resume_brief` without modifying work-area or cache state,
  plus opt-in `--memory-saves` to expose explicit `task_start`,
  `task_no_memory`, `memory_save_fact`, `memory_save_person`, and
  `memory_save_decision` tools routed through the single Memory writer.

## v0.0.3

- Save Decisions explicitly in Memory and report the exact saved record path
  for Facts, People and Decisions so the assistant can verify the result.
- Show a read-only resume brief with goals, next actions, selected-source
  availability and snapshot coverage, including from explicitly linked projects.
- Accept safe backup destination ancestor aliases on POSIX while continuing to
  reject a symbolic-link destination and destinations inside the work area.
- Update portable instructions for verified Memory saves and source-grounded
  continuation, with migration support for recognized older stock instructions.
- Require pypdf 6.19.0 or newer.
- Allow native installer acceptance to rerun one platform and preserve separate
  attempt receipts, with isolated Windows module loading and signature diagnostics.

## v0.0.2

Initial pre-alpha release. Apparatus adds portable files and a small toolchain
to local projects; your AI app does the work. It does not call model APIs or
require an Apparatus account.

- Set up a chosen work area or explicitly adopt existing folders, preserving
  project files, repositories, and custom instructions. Bind projects to shared
  context while keeping finished work in each project.
- Recall sourced Memory and correct, mark outdated, or forget People, Facts,
  and Decisions. Task Memory controls suppress automatic capture when requested;
  forgetting does not erase historical backups or control AI-provider retention.
- Register selected Library originals in place, extract supported documents,
  search with citations, and create grounded cards. Missing, changed, and
  partially extracted sources retain explicit coverage limits.
- Include seven portable Skills: task-first welcome, deliverable creation,
  research, on-demand checklist and weekly reviews, economizer, and humanizer.
  Repeated workflows can become editable learned Skills after user review.
  Economizer is guidance, not automatic model switching or a quota limit.
- Snapshot, restore, and export declared managed state without changing project
  Git repositories. Project documents and Library originals are outside this
  recovery coverage. Maintenance reports concrete repair actions.
- Remove the App-specific sharing gate. Ordinary file work follows the user's
  request and the AI app's permissions; existing credential protection remains.
- Provide the `apparatus-core` package with embedded starter files, a separate
  portable payload, Windows and macOS installers, flat setup scripts, and
  release checksums. Public native installers require verified platform signing.
- Require pypdf 6.16.1 or newer for the PDF extraction security fixes included
  during development.

Core needs file reading, file writing, and approved commands. Native Skill
discovery and tested AI-app behavior depend on the particular app and version;
this release does not claim universal certification. Cloud or team Library
services and advanced integrations remain future optional modules.

## v0.0.1

Unpublished signed candidate. Both platform signatures passed, but a workflow
dependency condition skipped PyPI publication. Version 0.0.2 corrects the
publication gate and adds on-demand native installer acceptance checks.
