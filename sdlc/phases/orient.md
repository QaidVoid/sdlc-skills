# Repository orientation

Runs at the start of a project or when the map is missing or wrong.

Produce the single map that every later agent reads. Describe what exists
and cite it. Do not judge code quality here.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`. When invoked
directly on a project without `.sdlc/`, run `$SDLC init` and fill the brief
first.
Follow `$KIT/references/loop.md` for the round.

## 1. Prepare

1. Read `.sdlc/config.toml`. Read each of
   `$KIT/references/{loop,schema,roles,layout}.md` only if this session has
   not read it yet.
2. Run `$SDLC new-run O`, then `$SDLC snapshot <round>`. Keep the printed
   baseline sha and roles.

At a workspace root, the repositories are already mapped. The scouts read
each repository's `.sdlc/orientation/` and map how the repositories fit
together, citing those maps and the code.

When status names a revision, the run is incremental. A cycle committed
code and left `orientation/stale.json`, which `$SDLC new-run O` reads, and
the snapshot holds the files changed since that revision. The scouts read
the existing map and the changed files and report what the changes made
wrong or missing. Replace the module files that changed, patch `INDEX.md`
and `journeys.md` from the confirmed claims, and keep every other file as
it is.

## 2. Scout in parallel

For each instance in `roles.txt`, run `$SDLC packet <round> <instance>`, then
spawn it on its assigned model with a prompt of one line that names the packet
path and says to do what it says. Spawn the scouts at once. Each writes
`<round>/<instance>.md` with kind `scout`. Every structural claim is
a finding with severity `info`, a `ref`, and a verbatim `quote`.

- `cartographer`: entry points, modules, boundaries, directory purpose.
- `pipewright`: the two or three request or data journeys that matter most,
  one claim per hop.
- `toolsmith`: exact build, test, lint, focused-test, mutation, and
  end-to-end commands, quoted from manifests, scripts, or CI. Commands, not
  guesses.
- `warden`: trust boundaries, global state, fragile invariants.

## 3. Verify and reconcile

For each scout report, run `$SDLC packet <round> v-<instance>` and spawn its
verifier on its assigned verifier model with the same one-line prompt. Then run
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
Start a new `O` run and replace the directory. Run `$SDLC new-run O --since
<rev>` to limit a refresh to the changes since a revision.

Return to the skill that invoked this one, or to `sdlc`.
