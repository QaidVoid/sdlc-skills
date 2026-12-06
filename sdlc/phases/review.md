# Deep review

Runs for a thorough review of a project, a path set, or the changes since a
revision, and as the input for audit mode.

Find real defects with evidence. A review that finds nothing is valid. A
claim without a cited, verified line is not.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for the round.

When the user invokes this skill directly, they want a review and nothing
else. On a project without `.sdlc/`, run `$SDLC init --mode review`. On a
folder of repositories, run `$SDLC init --workspace --mode review` instead,
and follow the workspace section of the `sdlc` skill: every repository gets
its own review first, then this skill reviews the folder.

At a workspace root, review what no single repository shows: contracts
between services, clients and SDKs against the services they call, auth and
tenancy across repositories, and duplicated logic. Give the researchers
each repository's `.sdlc/review/` as evidence, and cite it where it
applies. Review
mode needs no brief and no gate commands, and `sdlc status` reports `done`
once the review is written. Use audit mode through `sdlc` only when the user
also asks for fixes.

## 1. Scope

1. Read `.sdlc/config.toml`, `.sdlc/BRIEF.md` when it is filled in, and
   `.sdlc/orientation/INDEX.md` with the module files for the target. Read
   each of `$KIT/references/{loop,schema,roles,gates}.md` only if this session
   has not read it yet.
   If the orientation is missing, run `sdlc-orient` first and come back.
2. Pick the target: the whole repository, the paths the user named, or the
   changes since a revision. When the target is too large for one agent to
   read, start one run per top-level module from the orientation, such as
   one per repository in a folder of repositories. Finish every run before
   writing the review.
3. Run `$SDLC new-run R --slug <slug>` with `--subject <paths>` or
   `--since <revision>` when the target is narrower than the repository.
   Then run `$SDLC snapshot <round>`.

## 2. Research in parallel

For each instance in `roles.txt`, run `$SDLC packet <round> <instance>`, then
spawn it on its assigned model with a prompt of one line that names the packet
path and says to do what it says. Spawn the researchers at once. At a
workspace root, also name each repository's `.sdlc/review/` in the prompts.
Each writes `<round>/<instance>.md` with kind `researcher` and reads
the actual code: small targets top to bottom, large targets by the
orientation's module map with every important file read in full. A claim
without `ref` and a verbatim `quote` is removed, not softened. Use the
severity table in `schema.md` exactly.

## 3. Verify and reconcile

For each report with a non-nit finding, run `$SDLC packet <round> v-<instance>`
and spawn its verifier on its assigned verifier model with the same one-line
prompt. Run `$SDLC reconcile <round>` and follow `loop.md` until the verdict
is COMPLETE.

## 4. Write the review

1. Run `$SDLC review-report` with the final round of every run, such as
   `$SDLC review-report <run-1>/round-02 <run-2>/round-01`. With several
   runs, finding keys carry the run id, such as
   `R0002-identity/sentinel#F001`. It writes `.sdlc/review/` from the
   reconciled rounds, and a copy in each run's `FINAL/`:
   - `INDEX.md`: findings per area and severity, the critical and major
     findings with links, and coverage by instance and model,
   - one file per area, such as `security.md`, with every confirmed finding
     in full: location, quoted line, impact, fix, the verifier's reason or
     the arbiter's ruling, and the other instances that found it,
   - `refuted.md` and `questions.md`.
2. Replace the Summary placeholder in `INDEX.md` with three to six
   sentences: the overall state, the riskiest areas, and what to fix first.
   Write no praise. `sdlc status` treats the review as unfinished until the
   placeholder is gone.
3. Run `$SDLC lint-prose .sdlc/review/INDEX.md` and fix every problem. Update `.sdlc/HANDOFF.md` and run `$SDLC tmp --clean`.

Then stop when `mode` is `review` or the user invoked this skill directly.
Summarize the review for the user: the verdict, the confirmed findings by
severity, and the open questions. Change no code, write no spec, and commit
nothing. Otherwise return to `sdlc`.
