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

Publish only when all of these hold:

1. The user explicitly asked in this session to publish this draft.
2. `[pr] publish` holds the exact command. If it is empty, ask the user for
   it. Never build one from memory.
3. The user confirmed the command may push or mutate a remote.

Run `$SDLC run .sdlc/pr/publish --publish`. Read the log it names in full,
extract the PR URL, then run `$SDLC set <draft> status=open url=<url>`.

Stop and ask when the task is not committed, the command is missing, or
authorization is unclear.
