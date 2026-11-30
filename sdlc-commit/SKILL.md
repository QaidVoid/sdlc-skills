---
name: sdlc-commit
description: >
  Create exactly one semantic commit for one clean task after the mechanical
  commit gate passes, then verify and record it. The gate refuses anything
  that differs from the reviewed snapshot, leaves scope, edits frozen tests,
  changes a manifest without a package-manager receipt, or breaks the
  subject rules.
---

# Commit one clean task

A commit is the reviewed snapshot, byte for byte. Never use this skill for
work with open findings.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.

1. Run `$SDLC check-commit <task>`. It derives the changed paths from the
   VCS itself.
2. On FAIL, fix the cause, never the gate:
   - A missing accepted scope addition: append it to `Files in scope` as in
     `sdlc-task` step 6, then check again.
   - A bad subject: rewrite the task's `Commit subject`, then check again.
   - Anything that changes code: run `$SDLC set <task> status=implementing`
     and `$SDLC new-round --reopen <run>`, then continue `sdlc-task` at
     step 3.2 with a fresh builder whose packet names the gate failure.
3. On PASS, run the exact commit command it printed, then read the output to
   confirm the commit was created.
4. Run `$SDLC record-commit <task>`. It checks the commit against the
   subject and the reviewed files, sets the task to `committed`, and writes
   `VERIFICATION.md`. If it fails, report the problem to the user. Never
   rewrite history to fix it.
5. Run `$SDLC tmp --clean`, update `.sdlc/HANDOFF.md`, and return to
   `sdlc`.
