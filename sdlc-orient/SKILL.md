---
name: sdlc-orient
description: >
  Build one shared, cited map of a repository before review or spec work.
  Runs named scouts for layout, data flow, tooling, and risk surfaces in
  parallel, verifies every claim with independent verifiers, and writes
  .sdlc/orientation/. Use at the start of a project or when the map is
  missing or wrong.
---

# Repository orientation

Produce the single map that every later agent reads. Describe what exists
and cite it. Do not judge code quality here.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`. When invoked
directly on a project without `.sdlc/`, run `$SDLC init` and fill the brief
first.
Follow `$KIT/references/loop.md` for the round.

## 1. Prepare

1. Read `.sdlc/config.toml` and
   `$KIT/references/{loop,schema,roles,layout}.md`.
2. Run `$SDLC new-run O`, then `$SDLC snapshot <round>`. Keep the printed
   baseline sha and roles.

At a workspace root, the repositories are already mapped. The scouts read
each repository's `.sdlc/orientation/` and map how the repositories fit
together, citing those maps and the code.

## 2. Scout in parallel

Spawn one scout per instance in `roles.txt` at once, with its assigned
model. Each writes `<round>/<instance>.md` with kind `scout`. Every structural claim is
a finding with severity `info`, a `ref`, and a verbatim `quote`.

- `cartographer`: entry points, modules, boundaries, directory purpose.
- `pipewright`: the two or three request or data journeys that matter most,
  one claim per hop.
- `toolsmith`: exact build, test, lint, focused-test, mutation, and
  end-to-end commands, quoted from manifests, scripts, or CI. Commands, not
  guesses.
- `warden`: trust boundaries, global state, fragile invariants.

## 3. Verify and reconcile

Spawn one verifier per scout report on its assigned verifier model. Then run
`$SDLC reconcile <round>` and follow the verdict table in `loop.md`. A
research loop never reworks. It ends COMPLETE once every claim is confirmed,
refuted, or ruled on by the arbiter.

## 4. Write the map

Write `.sdlc/orientation/` from `$KIT/references/templates.md` using only
results the reconcile marked confirmed: `INDEX.md`, `journeys.md`,
`risks.md`, and one file under `modules/` per major module. Where two scouts
disagree, the verifier or arbiter ruling decides. Put toolsmith's commands
in the Commands section of `INDEX.md` exactly as quoted, mapped to the
`[commands]` keys they would fill. List refuted claims nowhere. List open
questions in their own section.

On a large tree, write the module files in parallel, one agent per module
on the `author` model, each with the confirmed claims for its paths.

Run `$SDLC lint-prose` on every file you wrote and fix every problem.

Refresh the map when the user asks or when a later phase finds it wrong.
Start a new `O` run and replace the directory.

Update `.sdlc/HANDOFF.md`, then return to the skill that invoked this one,
or to `sdlc`.
