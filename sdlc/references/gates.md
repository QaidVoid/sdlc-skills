# VCS, gates, commits, PRs, dependencies, and the engineering standard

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
`test_focused`, `mutate`, `e2e`, `bench`, and `size`, on the base revision.
It also runs `bench` and `size` when they are set, as a baseline for the
`perf` critic. They never block. With a dirty
working copy it uses a temporary jj workspace or git worktree under
`.sdlc/tmp/`, so it never needs the user to set work aside.

Nothing in the pack writes to `/tmp`. `sdlc run` points `TMPDIR`, `TMP`,
and `TEMP` at a fresh directory under `.sdlc/tmp/` for each command and
deletes it afterwards, so test suites that make temporary files keep them
in the project. It writes logs and receipts to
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
4. `bench` and `size` when they are set. The `perf` critic compares them
   with the baseline logs in `.sdlc/gates/`. They never fail the round by
   themselves.

`$SDLC run` refuses to leave the snapshot stale. If a command rewrites a
reviewed file, such as a formatter, it exits 2 and the change goes to the
next builder round.

## What the checks guarantee

The script checks stop mistakes and shortcuts on their own. The notary,
below, also stops an agent that sets out to forge a receipt. Each check
holds as follows:

- A citation to an unchanged file is checked against the snapshot
  revision, read through the VCS once a commit moves the base. A research
  round stays valid after commits. A fix loop still treats a moved base as
  drift.
- Each snapshot freezes `[review] block_on` and `rounds_max`, so editing
  the config cannot change the verdict of an open round. The next round
  picks up the new values.
- `config_sha` covers `[commands]`, `[dependencies]`, and `[run] env_pass`.
  Changing `[review]`, `[models]`, or `[pr]` leaves in-flight reports valid,
  so tuning never forces reruns.
- Commands get toolchain basics plus `[run] env_pass`, not the agent's
  whole environment. Values of passed variables whose names look secret
  are masked in logs.
- On Linux, `sdlc run` adopts every process a command detaches, even with
  a new session, and stops them when the command ends. The receipt counts
  them in `orphans`.
- A receipt records `stale` when the tree did not match the snapshot as
  the command started, and `drift` when the command changed it. Either
  fails the round.
- Agents never publish. `sdlc-pr` hands the user the command to run.

## Notary

Without the notary, a determined agent could write a receipt and log by
hand with matching hashes, because it has a shell and nothing is secret.
`sdlc notary` closes that gap. Run it outside the agent's sandbox:

```sh
sdlc notary ~/src/project
```

It keeps an Ed25519 key in `~/.local/state/sdlc/notary/` and lists the
folders it serves there. From then on, in those folders:

- `sdlc run` and `sdlc gates` send the request to the notary. It runs the
  CLI in a sandboxed runner that cannot see the key, and signs each
  receipt the runner reports with `ssh-keygen -Y sign`.
- Every check verifies the signature. An unsigned, edited, or hand-written
  receipt invalidates the round.
- The notary pins each project's `config_sha` when it starts. If the
  commands change, it refuses to run until the user restarts it.
- `sdlc notary <folder> --forget` stops requiring signatures there.

The runner is wrapped in `bailey run --profile sdlc-runner` by default.
Copy `$KIT/templates/bailey-runner.toml` to
`~/.config/bailey/profiles/sdlc-runner.toml` and grant your toolchains.
`--sandbox` names another wrapper, and `--sandbox none` accepts that
commands could read the key.

The guarantee needs the agent itself to run in a sandbox that hides the
key and keeps the skill pack and `.sdlc/config.toml` read-only. Merge
`$KIT/templates/bailey-agent.toml` into the agent's bailey config. These
gaps remain:

- An agent that can write the CLI or the config can change the checks.
  The sandbox exists to prevent that.
- The runner shares the project with the agent, so an agent that edits
  files while a command runs and restores them afterwards is not caught.
- Reports, `RECONCILED.md`, and frozen test manifests are not signed. The
  receipts they depend on are.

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
publishing. Agents never publish. When the user asks to publish a draft,
`sdlc-pr` prints `[pr] publish` for the user to run, and records the URL
they report back. No push or remote mutation happens from an agent.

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

## Engineering standard

This is the single source for how code is built and judged. Other files
point here. Every builder plans to it, and every critic reviews against it.

A violation blocks only when the critic can show what it costs: a scenario
that produces a wrong result, a failing check, or a measurement. A
violation of the first four parts with such a cost is `major`. Without one
it is `minor` and goes to follow-ups. Taste, naming, and structure a critic
would have chosen differently are never blocking by themselves.

### Fix the cause, not the symptom

- Find the root cause before changing code. A special case, a retry, a
  catch-all handler, or a flag that hides a defect is a patch, not a fix.
- When the clean fix needs a change to existing structure, make that change.
  If it is too large for the task, the builder reports it, and the
  orchestrator adds a refactor task that this task depends on. Never ship
  the patch "for now".
- Never leave dead code, commented-out code, duplicated logic, or a TODO.
  Work that remains goes to `FOLLOWUPS.md` with a reason.

### Earn every limitation

A limitation is acceptable only when it names a real constraint: an
external API, a platform rule, a non-goal in the brief, or a cost measured
and written down. "Out of scope", "complex", or "would take longer" is not
a constraint. The builder lists each limitation with its constraint in its
report. A critic who sees a way to remove the limitation without giving up
correctness, performance, or clarity reports it as minor. It is major only
when the limitation breaks an acceptance criterion.

### Design for the long term, and no further

- Fit the existing architecture and conventions. Put code where a reader
  would look for it. Name things for what they mean in the domain.
- Make the change easy to extend in the direction the brief points, and no
  other. No speculative abstraction, configuration knob, plugin point, or
  generic layer for a single caller. Two real callers, or a requirement in
  the spec, justify an abstraction.
- Keep modules small and focused, with clear ownership of state and errors.
- Prefer the standard library and code already in the project over a new
  dependency.
- In a rewrite, port the meaning, never the syntax. Follow the translation
  map in `specs/migration/INDEX.md`, and write the target's idioms.

### Performance ambition

Assume large headroom remains. The current speed is a number to beat, never
a ceiling.

- Every brief states performance targets, or says they do not matter. A
  rewrite of an existing tool always sets stretch targets against the
  original: a workload, the reference number, and a target many times
  faster. An order of magnitude is the normal ambition for a rewrite. 100x
  is a fair target when the original does redundant work.
- Before building, explore designs that could reach the target: the
  algorithm, data layout, allocation and copying, the I/O strategy,
  batching, caching, parallelism, and vectorization. Estimate each one and
  keep the reasoning in `specs/PERF.md`.
- A target may be missed only with a floor proof. The proof is a profile
  showing where the time goes, plus a lower bound for that work, such as
  bytes moved over memory bandwidth or the minimum number of system calls.
  A `bench` result that misses a target in the brief or `PERF.md`, without
  that proof, is a `major` finding.
- A concrete opportunity of 2x or more on a hot path that `bench` measures,
  at no cost to correctness or clarity, is a `major` finding when the brief
  sets a target the change misses. Otherwise, and for smaller or
  speculative ideas, it is `minor` and goes to follow-ups.
- Speed never excuses unclear code. Keep a fast path behind a clean
  interface, and state its measured gain.

### Performance and size

- Choose data structures and algorithms for the real input sizes. Avoid
  quadratic work, repeated I/O, N+1 queries, unbounded memory, and blocking
  calls on hot paths.
- Do no work that is not needed: no redundant allocation, copying,
  serialization, or recomputation in loops.
- For shipped artifacts, keep binary and bundle size in check: no heavy
  dependency for a small feature, tree-shakeable imports, lazy loading for
  code not needed at startup.
- When `[commands] bench` or `size` is set, the `perf` critic compares the
  round's numbers with the baseline. A regression needs a stated reason
  that the brief accepts.
- When performance needs extra complexity, the builder states the measured
  reason in its report.

### Code rules

- No comment narrates what the code does. A comment is allowed only to
  explain why: a non-obvious invariant, a workaround for an external
  defect, or a constraint the code cannot express. Comments and doc
  comments follow `style.md`: short, specific, and free of filler.
- Public modules, functions, types, fields, and exported APIs have doc
  comments.
- No spec, epic, story, task, acceptance, finding, or decision id appears in
  source, tests, comments, or commit messages. Write the underlying fact.
- Every fixed correctness defect gets a regression test that fails without
  the fix.
