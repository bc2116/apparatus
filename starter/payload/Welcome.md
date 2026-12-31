# Welcome to your Apparatus workspace

This folder is your workspace: the place where you and your AI assistant keep
your work organized, safe, and easy to pick back up — today, next week, or six
months from now.

**You don't need to learn anything technical.** Talk to your assistant in plain
language. It knows how this workspace is organized and follows its rules.

## What's here

- **Goals** — what you're working toward, each with a clear "done when".
- **Your project folders** — keep each effort's working files and finished
  deliverables together, using your existing folder names.
- **Library** — source documents you drop in. When your assistant uses them,
  it tells you which one it used. If a search finds no matching evidence,
  it says what it tried and flags any missing or outdated sources.
- **Memory** — what your assistant remembers for you: durable facts, and the
  people and organizations you work with. Decisions live in Memory too; existing
  Decisions folders remain readable in place.
- **System** — machinery your assistant uses to keep the rules. You're welcome
  to look; you'll rarely need to.

## Three promises this workspace makes

1. **You direct outside actions.** Your assistant follows your request and your
   AI app's permissions for sending, copying, exporting, or publishing.
   Apparatus adds no extra approval step and provides no sending service.
2. **Credentials are redacted before managed writes.** The existing rules cover
   passwords, API keys, tokens, private keys, and high-confidence government or
   payment identifiers. Personal details are labeled as they are saved. Say
   "don't remember this task" to stop subsequent Memory and automatic capture
   for that task. Requested work files still save normally. Exported backups
   preserve historical files and do not sanitize them.
3. **Snapshots help you recover.** When snapshots are on and the task allows
   automatic saves, the work area can save its managed records and instructions.
   Project files and Library originals are not included. Restoring a snapshot
   preserves later additions and may bring back older Memory. A task's no-save choice survives
   restore; old copies and your AI app's history are not erased.

## Your existing projects

One chosen work area holds Goals, Memory, System and one Library. Your project
folders stay beside them; no enclosing Projects or central Deliverables folder is
required. Your assistant can enroll an existing folder with `apparatus init
WORKAREA --adopt` and connect a project with `apparatus project bind PROJECT
--workspace WORKAREA`. Existing files, instructions and repositories stay in place;
conflicts are reported before a scoped change. Each project points explicitly to
its selected work area, so a nearby folder is never guessed.

## Getting started

Ask for something real: “Summarize the document in my Library” or “Help me
write a project update.” Your assistant uses the relevant Skill, asks only for
missing essentials, checks the work and saves the requested file in its project.
There is no setup questionnaire to complete first.

Useful defaults are already available. Your existing preferences stay in place,
and you can change them later by asking. Checklist and weekly reviews happen
only when requested. Say “don't remember this task” when you want the requested
work saved without adding new Memory or automatic captures.

Your assistant can keep larger work economical with small, bounded teams when
your AI app supports them, and make a light prose pass when it helps. These
Skills follow your request and preferences; simple work stays simple.

When a workflow proves useful repeatedly, your assistant can offer an editable
Skill draft. Review it once before adopting it for future work. You can decline
without delaying the task; no-save tasks do not create learned drafts.

After saving a reusable report or guide, your assistant may offer to add its
original to your Library and make a small grounded card. You can ignore or decline
without delaying completion. No-save tasks skip that offer and card capture.
