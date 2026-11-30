# VCS, gates, commits, PRs, dependencies, and code rules

`$SDLC` means `python3 $KIT/bin/sdlc`.

## VCS

`sdlc` detects the VCS on every call. `jj root` comes first, then git.
In a jj repo, including a colocated one, use only jj commands. Never mix the
two.

With no VCS, orientation, review, and spec work run, but task, commit, and
close phases cannot. Ask the user to version the project.

In jj, check `snapshot.auto-track`. `sdlc status` warns when it is not
`all()`. In that case, run `jj file track <new files>` before every
snapshot, or new files are missing from review and commit.

A task starts from a clean working copy. `$SDLC base` refuses a dirty one.
Ask the user to set unrelated changes aside rather than committing them.

## Baseline gates

`$SDLC gates` runs every `[commands]` key except the tool keys
`test_focused`, `mutate`, and `e2e`, on the base revision. With a dirty
working copy it uses a temporary jj workspace or git worktree, so it never
needs the user to set work aside. It writes logs and receipts to
`.sdlc/gates/` and the results to `.sdlc/VERIFY.md`.

- A failing `build` blocks, and `sdlc status` reports `blocked` until the
  gates pass. Without a build, nothing can be verified.
- Any other key that fails on the untouched baseline becomes advisory. Its
  failures no longer block tasks, and the `standards` critic checks its log
  for diagnostics in changed files. Record each advisory key in
  `DECISIONS.md` and add a follow-up to fix the debt.
- A config change to `[commands]` or `[dependencies]` changes `config_sha`.
  `sdlc status` then returns to the gates phase, and every in-flight report
  must be redone.

## Task gates

After the builder finishes and the round is snapshotted, run into
`<round>/checks`:

1. every gate key, one `$SDLC run <round>/checks <key>` each,
2. `test_focused` with the test author's filter and
   `--repeat <[run] flaky_runs>`, so a flaky new test fails the round,
3. `mutate` when it is set. Its result is input for the `tests` critic and
   never fails the round by itself.

`$SDLC run` refuses to leave the snapshot stale. If a command rewrites a
reviewed file, such as a formatter, it exits 2 and the change goes to the
next builder round.

## Commit gate

`$SDLC check-commit <task>` passes only when all of the following hold:

1. The latest round of the task's run still reconciles to COMPLETE. The
   gate re-runs reconciliation, so deleted receipts or edited reports fail.
2. The working copy holds exactly the reviewed changes, byte for byte,
   deletions included.
3. Every changed path is in `Files in scope`, `Tests in scope`, or the test
   author's files. Scope entries may be paths, globs, or directories ending
   in `/`.
4. A changed manifest or lockfile has a successful `sdlc run --dep`
   receipt. Then every `[review] manifest_globs` path is in scope, so
   `cargo add` may change `Cargo.lock` too.
5. Frozen tests are unchanged.
6. A `test_first` task has a failing red run on record in any of its
   runs.
7. The subject is `type: message` or `type(scope): message` with a
   conventional type, at most 68 characters, one line, no trailing period,
   and no spec, task, finding, or run id.
8. No added line mentions a spec, story, task, or acceptance id.
9. Nothing under `.sdlc/` is tracked.

On PASS it prints the exact commit command, with jj paths written as
`root-file:` filesets so brackets and spaces are safe. After committing,
`$SDLC record-commit <task>` re-runs reconciliation, checks the message and
the committed bytes of every reviewed file, sets the task to `committed`,
and writes `VERIFICATION.md`. A failed gate after COMPLETE reopens the task
with `$SDLC new-round --reopen <run>`.

A file the builder needed outside the original scope is listed in its
report under `scope_additions`. The `integration` critic judges it. After
the round completes, the orchestrator appends it to `Files in scope` with
its reason and records a decision.

Doc-only typo fixes and small cleanup are never committed alone. They go to
`FOLLOWUPS.md` and are triaged into a cleanup task when the epic closes.

## PR gate

`sdlc-pr` always drafts locally first. A config value never authorizes
publishing. Publishing needs an explicit request from the user in the
current session that names what to publish, and `[pr] publish` set to the
exact command. If `publish` is empty, ask for it. Never build a substitute
command from memory. No push or remote mutation happens before that request.

## Dependency policy

`supply` runs on every task and close run whose change touches a path in
`[review] manifest_globs`, and in every deep review. It answers four
questions:

1. Is the dependency necessary? Check the standard library and the
   project's own code first. Prefer the smallest change that needs no new
   package.
2. Is it maintained? Report recent releases, issue activity, and archive
   status with dates you observed, not guesses.
3. What does it cost? Report its transitive dependency count and how much of
   it the task uses. Flag a large tree for a small feature.
4. Was it added with the package manager? The builder must run
   `$SDLC run <round>/deps --dep "<command>"` with a command from
   `[dependencies] add_prefixes`. Hand-editing a manifest is forbidden, even
   when the lockfile is regenerated afterwards.

A dependency without a written necessity reason in the builder report is a
`major` finding. An archived or unmaintained dependency is `major`. A
dependency that duplicates project code is `minor`, with the replacement
named. A dependency in `[dependencies] deny` is `critical`.
`[dependencies] allow` is a hint, not a waiver.

## Code rules

This is the single source for code rules. Other files point here.

- No comment narrates what the code does. A comment is allowed only to
  explain why: a non-obvious invariant, a workaround, or a constraint the
  code cannot express.
- Public modules, functions, types, fields, and exported APIs have doc
  comments.
- No spec, epic, story, task, acceptance, finding, or decision id appears in
  source, tests, comments, or commit messages. Write the underlying fact.
- No speculative abstraction, configuration knob, or plugin point for a
  single caller.
- Prefer simple, readable, maintainable, performant code. When complexity
  is needed for performance, the builder states why in its report.
- Every fixed correctness defect gets a regression test that fails without
  the fix.
