---
name: sdlc-pr
description: >
  Draft a pull request locally for one committed task or one closed epic.
  Publishing is a separate step that needs an explicit request in the
  current session and a [pr] publish command. Use when sdlc status reports
  the pr phase, or when the user asks for a PR.
---

# Pull requests

Config sets the cadence. It never grants permission to publish. Never push
or create a pull request unless the user explicitly asks in this session.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.

## 1. Draft locally

1. Read `.sdlc/config.toml`, the task or epic, each task's
   `VERIFICATION.md`, and the PR gate in `$KIT/references/gates.md`.
2. Confirm every covered task is `committed`. Stop otherwise.
3. Cover the target that status or the user named. With no target, draft
   one task.
4. Write `.sdlc/pr/PR-<scope>.md` from `$KIT/references/templates.md`:
   - title from the commit subjects,
   - what changed and why, from the task goals, without spec ids,
   - the commit hashes,
   - the test plan from the gate receipts with their exit codes,
   - remaining risk from the follow-ups and NEEDS_USER rulings.
5. Run `$SDLC lint-prose` on the draft and fix every problem. Write it the
   way the PR example in `$KIT/references/style.md` reads.
6. List the covered tasks and epics in the draft's frontmatter, so status
   stops asking for this draft. Update `.sdlc/HANDOFF.md` and return to
   `sdlc`.

## 2. Publish only on request

You never run the publishing command. When the user asks in this session
to publish a draft:

1. Check that every task the draft covers is committed.
2. Print `[pr] publish` exactly as configured, and tell the user to run it
   themselves, for example with `!` in the harness. If it is empty, ask
   the user for their command. Never build one from memory.
3. When the user reports the PR URL, run
   `$SDLC set <draft> status=open url=<url>`.
