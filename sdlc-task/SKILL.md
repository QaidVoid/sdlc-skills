---
name: sdlc-task
description: >
  Implement one task test-first. A fresh test author writes failing tests
  from the acceptance criteria, a fresh builder makes them pass, then
  risk-tiered parallel critics, independent verifiers, and an arbiter review
  the same snapshot. Rework until no blocking finding remains. Use for one
  task from the specs.
---

# Implement and review one task

You orchestrate one task. You never write the code or the tests yourself,
and you never overrule a critic without the arbiter.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for every round.

## 1. Start

1. Read `.sdlc/config.toml`, the task file, its story,
   `.sdlc/orientation/INDEX.md` with the module files the task touches, and
   `$KIT/references/{loop,schema,roles,gates}.md`. Builder and critic
   packets carry the same module files, not the whole map.
2. If the task is already active, resume from its latest round instead of
   starting over. If status sent you through `sdlc-gates` while the task was
   active, its reports carry a stale config. Run
   `$SDLC new-round --reopen <run>` and continue at step 4.
   To resume a parked task, run the `restore` command from its frontmatter,
   set it to `implementing`, run `$SDLC new-round --reopen <run>`, and
   continue at step 3.2.
3. Run `$SDLC base`. It refuses a dirty working copy. If the epic's
   `base_rev` is empty, run `$SDLC set <epic> base_rev=<printed revision>`.
4. Run `$SDLC new-run T --task <task id>`.

In rewrite mode, the test author and builder packets add
`$KIT/references/migration.md`, `specs/migration/INDEX.md`, and the
inventory files that hold the task's `ports`. For a task with
`ports`, the test author records parity fixtures by running the original,
and the `parity` critic reviews the round.

For an `area: docs` task, the builder packet adds
`$KIT/references/docs-site.md` and `specs/DOCS.md`, and the `docs` and
`docs_verify` gate keys prove the site builds and its examples run. Give the
`visual` critic a browser tool when the harness has one.

## 2. Write failing tests first

Skip this step when `test_first` is false.

1. Run `$SDLC set <task> status=tests`.
2. Spawn a fresh `test-author` on the `test_author` model printed by
   `new-run` or `new-round`. Its packet has
   the task, its story, the `Interface`, `Tests in scope`, the test rules in
   `roles.md`, and the output path `<round>/test-author.md`. It never sees an
   implementation.
3. Run `$SDLC run <round>/red test_focused --filter <filter>`, or
   `$SDLC run <round>/red test` when `test_focused` is empty. It must fail.
   If it passes, the tests do not test the new behavior. Respawn the test
   author once with the log. If it passes again, park the task as in
   step 5.5.
4. Run `$SDLC freeze <round>/tests.sha256 <test files>`.

## 3. Build

1. Run `$SDLC set <task> status=implementing`.
2. Spawn a fresh `builder` on the `builder` model printed for this round.
   Its packet has the
   task, its story, the orientation excerpt, the test files and filter, the
   engineering standard and dependency policy in `gates.md`, its output path
   `<round>/builder.md`, and from round 2 the previous `RECONCILED.md`. It
   adds dependencies only with `$SDLC run <round>/deps --dep "<command>"`.
3. Run `$SDLC freeze --check <latest tests.sha256 in the run>`. If a frozen
   test changed, respawn the builder with the output, telling it to restore the
   tests and use `test_disputes` instead.
4. In jj with `auto-track` not `all()`, run `jj file track` on the new
   files.

## 4. Snapshot and gate

1. Run `$SDLC set <task> status=reviewing`, then `$SDLC snapshot <round>`.
   It prints the critics for this task's risk tier, plus `supply` when a
   manifest changed.
2. Run into `<round>/checks`:
   - `$SDLC run <round>/checks <key>` for every gate key,
   - `$SDLC run <round>/checks test_focused --filter <filter> --repeat
     <flaky_runs>` when `test_focused` is set,
   - `$SDLC run <round>/checks mutate` when `mutate` is set,
   - `$SDLC run <round>/checks bench` and `size` when they are set.
3. If any gate failed, skip the critics and reconcile now. The round becomes
   REWORK with the failing logs as open items.

## 5. Critique, verify, reconcile

1. Spawn every instance in `roles.txt` at once, each with the model
   `snapshot` assigned. Each packet has the snapshot,
   `diff.patch`, `subject.txt`, the receipts, the builder report, the task
   and story, and from round 2 the previous `RECONCILED.md`. The `tests`
   critic also gets the mutation log. The `standards` critic also gets the
   logs of advisory keys. The `perf` critic also gets the `bench` and `size`
   logs from `.sdlc/gates/` as the baseline.
2. Spawn verifiers on their assigned verifier models, then run
   `$SDLC reconcile <round>` and follow `loop.md`.
3. On ARBITRATE, spawn the `arbiter` on the model `snapshot` printed.
4. On REWORK, run `$SDLC new-round <run>`. If an UPHELD ruling says a frozen
   test is wrong, spawn a fresh test author first to fix that test, then
   freeze again in the new round. Go back to step 3.2 with a fresh builder.
5. On NEEDS_USER or BLOCKED, run `$SDLC park <task>`. It sets the work
   aside, marks the task blocked, and prints the restore command. Add the
   task's entry to `BLOCKED.md` with the `RECONCILED.md` path and the restore
   command, and return to `sdlc`. Other tasks continue.

## 6. Finish

On COMPLETE:

1. For each `scope_additions` entry the round accepted, append the path to
   the task's `Files in scope` with its reason, and log a decision.
2. If the builder found the spec wrong, record it in a `CHANGES/` record and
   update the affected spec files.
3. If the builder reported a structural change the clean fix needs beyond
   this task, add a refactor task with a `CHANGES/` record, and make the
   affected queued tasks depend on it.
4. Run `$SDLC set <task> status=clean`, update `.sdlc/HANDOFF.md`, and
   return to `sdlc`. Never commit from this skill.
