# Dry-run release — not published to PyPI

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
