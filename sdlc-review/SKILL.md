---
name: sdlc-review
description: >
  Run an in-depth review with named parallel researchers and independent
  verifiers. Settles every finding as confirmed, refuted, or an open
  question, then writes .sdlc/REVIEW.md. Use for a thorough audit of a
  project, a path set, or the changes since a revision, or to produce input
  for specs in audit mode.
---

# Deep review

Find real defects with evidence. A review that finds nothing is valid. A
claim without a cited, verified line is not.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for the round.

When the user invokes this skill directly, they want a review and nothing
else. On a project without `.sdlc/`, run `$SDLC init --mode review`. Review
mode needs no brief and no gate commands, and `sdlc status` reports `done`
once `REVIEW.md` exists. Use audit mode through `sdlc` only when the user
also asks for fixes.

## 1. Scope

1. Read `.sdlc/config.toml`, `.sdlc/BRIEF.md` when it is filled in,
   `.sdlc/ORIENTATION.md`, and `$KIT/references/{loop,schema,roles,gates}.md`.
   If the orientation is missing, run `sdlc-orient` first and come back.
2. Pick the target: the whole repository, the paths the user named, or the
   changes since a revision. When the target is too large for one agent to
   read, start one run per top-level module from the orientation.
3. Run `$SDLC new-run R --slug <slug>` with `--subject <paths>` or
   `--since <revision>` when the target is narrower than the repository.
   Then run `$SDLC snapshot <round>`.

## 2. Research in parallel

Spawn one researcher per instance in `roles.txt` at once, with its assigned
model. Each writes `<round>/<instance>.md` with kind `researcher` and reads
the actual code: small targets top to bottom, large targets by the
orientation's module map with every important file read in full. A claim
without `ref` and a verbatim `quote` is removed, not softened. Use the
severity table in `schema.md` exactly.

## 3. Verify and reconcile

Spawn one verifier per report with a non-nit finding, on its assigned
verifier model. Run `$SDLC reconcile <round>` and follow `loop.md` until the
verdict is COMPLETE.

## 4. Write the review

Write the run's `FINAL.md` in the run directory and copy it to
`.sdlc/REVIEW.md`, using the outline in `$KIT/references/templates.md`:

1. Scope, target, baseline, and config sha.
2. Confirmed findings by severity with key, `path:line`, impact, and fix.
3. Refuted findings with the evidence that settled them.
4. Open questions from NEEDS_USER rulings.
5. Coverage: which roles read which paths.

Write no praise. Run `$SDLC lint-prose .sdlc/REVIEW.md` and fix every
problem. Update `.sdlc/HANDOFF.md` and run `$SDLC tmp --clean`.

Then stop when `mode` is `review` or the user invoked this skill directly.
Summarize the review for the user: the verdict, the confirmed findings by
severity, and the open questions. Change no code, write no spec, and commit
nothing. Otherwise return to `sdlc`.
