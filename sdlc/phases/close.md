# Close an epic

Runs once every task of an epic is committed or dropped, when `sdlc status` reports
the close phase.

Tasks that are clean one at a time can still break each other. This phase
reviews the epic as a whole.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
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
   For each, run `$SDLC packet <round> <instance>`, then give it a prompt of
   one line that names the packet path and says to do what it says. When no
   other epic remains open, also name the global acceptance criteria in
   `INDEX.md` in each prompt. `integration` must find evidence for every
   criterion. `adversary` hunts for cross-task breakage.
4. Spawn a verifier only for each report that needs one, on its assigned
   verifier model, with `$SDLC packet <round> v-<instance>` and the same
   one-line prompt. Run `$SDLC reconcile <round>`, and follow `loop.md`,
   which says which reports need a verifier.

## 3. Act on the verdict

- COMPLETE: run `$SDLC set <epic> status=done` and return to `sdlc`.
- REWORK: do not edit code here. Write one fix task per group of open items
  in `<round>/OPEN.md`, `test_first: true` for behavior defects, with the
  finding in its goal. Record a `CHANGES/` record and return to `sdlc`.
  When those tasks are committed, this phase runs again with a new close run.
- The third close run of an epic that still has open items, or
  NEEDS_USER: set the epic to `blocked`, add its `BLOCKED.md` entry, and
  return to `sdlc`.
