---
name: sdlc-gates
description: >
  Record the executable definition of done. Runs every gate command once on
  the untouched baseline with logged receipts, marks pre-existing failures
  advisory, and writes .sdlc/VERIFY.md. Use after specs are clean and again
  whenever [commands] or [dependencies] change.
---

# Verification gates

A task is done when the project's own commands pass with recorded evidence,
not when the code looks right.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.

1. Read `.sdlc/config.toml` and the baseline gates section of
   `$KIT/references/gates.md`.
2. Run `$SDLC gates`. It runs every gate key on the base revision, writes
   `.sdlc/gates/`, and writes `.sdlc/VERIFY.md`. When the working copy has
   changes, it runs in a temporary jj workspace or git worktree of the base
   revision, so work in progress is never measured or disturbed.
3. If it exits 1, the build fails on the baseline. Write a `## project`
   entry in `.sdlc/BLOCKED.md` with the log path and ask the user. Do not
   call it a task failure. Gates measure the committed base revision, so
   the fix must be committed before `$SDLC gates` runs again.
4. For each advisory key, add a decision to `DECISIONS.md` and a follow-up
   to `FOLLOWUPS.md` to pay down that debt.
5. If `test_focused` is empty, record a decision that the red check falls
   back to the full `test` key and the flaky check is skipped, and suggest a
   focused command to the user in the summary.

Never edit `VERIFY.md` by hand. Update `.sdlc/HANDOFF.md`, then return to
`sdlc`.
