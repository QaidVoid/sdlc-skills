---
name: sdlc-close
description: >
  Close an epic once all its tasks are committed. Triages follow-ups into a
  cleanup task, then reviews everything the epic changed as one diff with
  close critics, the end-to-end command, and the acceptance criteria of
  every story, plus the global criteria for the last epic. Problems become
  new fix tasks. Use when sdlc status reports the close phase.
---

# Close an epic

Tasks that are clean one at a time can still break each other. This phase
reviews the epic as a whole.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for the round.

## 1. Triage follow-ups

Skip this step when the epic status is already `closing`.

1. Read the open `- [ ]` lines in `.sdlc/FOLLOWUPS.md` that belong to this
   epic's runs.
2. Group the ones worth fixing into one cleanup task in the epic, with
   `risk: low` and `test_first` set by whether behavior changes. Record it in
   a `CHANGES/` record. Mark each line `- [x] <task id>`.
3. Mark the rest `- [-] dropped: <reason>`.
4. Run `$SDLC set <epic> status=closing`. If you added a task, return to
   `sdlc`. Status schedules it, then sends you back here.

## 2. Review the whole epic

1. Run `$SDLC new-run X --epic <epic>`, then `$SDLC snapshot <round>`. The
   subject is every file changed since the epic's `base_rev`.
2. Run every gate key into `<round>/checks`, and `e2e`, `bench`, and `size`
   when they are set. Reconcile requires a receipt for each one.
3. Spawn every instance in `roles.txt` at once, with its assigned model.
   Each packet has the epic, all its stories with their acceptance
   criteria, `diff.patch`, and the receipts. When no other epic remains open, add the global acceptance
   criteria from `INDEX.md`. `integration` must find evidence for every
   criterion. `adversary` hunts for cross-task breakage.
4. Spawn verifiers, run `$SDLC reconcile <round>`, and follow `loop.md`.

## 3. Act on the verdict

- COMPLETE: run `$SDLC set <epic> status=done`, update
  `.sdlc/HANDOFF.md`, and return to `sdlc`.
- REWORK: do not edit code here. Write one fix task per open item group in
  the epic, `test_first: true` for behavior defects, with the finding in its
  goal. Record a `CHANGES/` record and return to `sdlc`. When those tasks
  are committed, this phase runs again with a new close run.
- The third close run of an epic that still has open items, or
  NEEDS_USER: set the epic to `blocked`, add its `BLOCKED.md` entry, and
  return to `sdlc`.
