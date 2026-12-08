# Implement and review one task

Runs for one task from the specs, from its failing tests to a clean review.

You orchestrate one task. You never write the code or the tests yourself,
and you never overrule a critic without the arbiter.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for every round.

## 1. Start

1. Read `.sdlc/config.toml`, the task file, its story, and
   `.sdlc/orientation/INDEX.md` with the module files the task touches. Read
   each of `$KIT/references/{loop,schema,roles,gates}.md` only if this session
   has not read it yet. The builder packet names the module files of the
   story's affected modules, not the whole map.
2. If the task is already active, resume from its latest round instead of
   starting over. If status sent you through `sdlc-gates` while the task was
   active, its reports carry a stale config. Run
   `$SDLC new-round --reopen <run>` and continue at step 4.
   To resume a parked task, run the `restore` command from its frontmatter,
   set it to `implementing`, run `$SDLC new-round --reopen <run>`, and
   continue at step 3.2.
3. Run `$SDLC base`. It refuses a dirty working copy. If the epic's
   `base_rev` is empty, run `$SDLC set <epic> base_rev=<printed revision>`.
4. Run `$SDLC new-run T --task <task id>`, adding `--workspace` when status
   said `tasks`. With a workspace, every agent of this task, the test author
   and builder included, works in the printed `.sdlc/ws/<task>/` folder, not
   the project root. The `sdlc` commands find the folder from the run, so
   run them as usual.

In rewrite mode, the prompts of the test author and the builder also name
`$KIT/references/migration.md`, `specs/migration/INDEX.md`, and the
inventory files that hold the task's `ports`. For a task with
`ports`, the test author records parity fixtures by running the original,
and the `parity` critic reviews the round.

For an `area: docs` task, the builder's prompt also names
`$KIT/references/docs-site.md` and `specs/DOCS.md`, and the `docs` and
`docs_verify` gate keys prove the site builds and its examples run. Give the
`visual` critic a browser tool when the harness has one.

## 2. Write failing tests first

Skip this step when `test_first` is false.

1. Run `$SDLC set <task> status=tests`.
2. Spawn a fresh `test-author` on the `test_author` model printed by
   `new-run` or `new-round`: run `$SDLC packet <round> test-author`, then give
   it a prompt of one line that names the packet path and says to do what it
   says. The packet names the task, its story, and the report path. A test
   author never sees an implementation.
3. Run `$SDLC run <round>/red test_focused --filter <filter>`, or
   `$SDLC run <round>/red test` when `test_focused` is empty. It must fail.
   If it passes, the tests do not test the new behavior. Respawn the test
   author once with a new packet and the log path in its prompt. If it passes
   again, park the task as in step 5.5.
4. Run `$SDLC freeze <round>/tests.sha256 <test files>`.

## 3. Build

1. Run `$SDLC set <task> status=implementing`.
2. Spawn a fresh `builder` on the `builder` model printed for this round:
   run `$SDLC packet <round> builder`, then give it a prompt of one line that
   names the packet path and says to do what it says. The builder adds
   dependencies only with `$SDLC run <round>/deps --dep "<command>"`.
3. Run `$SDLC freeze --check <latest tests.sha256 in the run>`. If a frozen
   test changed, respawn the builder with a new packet and a prompt that quotes
   the output, tells it to restore the tests, and says to use `test_disputes`
   instead.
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
   `snapshot` assigned. For each, run `$SDLC packet <round> <instance>`, then
   give it a prompt of one line that names the packet path and says to do what
   it says. The `perf` critic's prompt also names the `bench` and `size` logs
   in `.sdlc/gates/` as the baseline.

   From round 2, `roles.txt` holds only the instances with open items and
   one reviewer of the delta. Each re-checks its open items and reviews only
   `delta.patch` for new problems.
2. Spawn a verifier only for each report that needs one, on its assigned
   verifier model, with `$SDLC packet <round> v-<instance>` and the same
   one-line prompt. Then run `$SDLC reconcile <round>` and follow `loop.md`,
   which also says which reports need a verifier.
3. On ARBITRATE, spawn the `arbiter` on the model `snapshot` printed, with
   `$SDLC packet <round> arbiter` and the same prompt.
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
4. Run `$SDLC set <task> status=clean` and return to `sdlc`. Never commit
   from this skill.
