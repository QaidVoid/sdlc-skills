# Spec review

Runs after `sdlc-spec` and before implementation, to critique one epic's
spec until no blocking finding remains.

Review documents, not code. The spec must be buildable and testable without
guesswork.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for every round.

## 1. Start

1. Read `.sdlc/config.toml`, `.sdlc/BRIEF.md`, the source review if any, and
   the epic directory. Read each of
   `$KIT/references/{loop,schema,roles,templates}.md` only if this session
   has not read it yet.
2. Run `$SDLC set <epic> status=review`.
3. Run `$SDLC new-run S --epic <epic>`, then `$SDLC snapshot <round>`. The
   snapshot covers the epic's spec files and `INDEX.md`, so citations into
   them are checked like code.

## 2. Critique in parallel

For each instance in `roles.txt`, run `$SDLC packet <round> <instance>`, then
spawn it at once on its assigned model with a prompt of one line that names the
packet path and says to do what it says. Each writes `<round>/<instance>.md`
with kind `critic`.

- `spec-logic`: contradictions, ambiguity, behavior that cannot happen, and
  plans that work around a defect instead of fixing its cause.
- `spec-coverage`: every source item and acceptance id has an owner.
- `spec-testability`: every criterion is observable, and every test_first
  task has an Interface the tests can use.
- `spec-consistency`: naming, paths, links, scopes that miss files a real
  change needs, dependency order, cross-story conflicts.

A finding that says "unclear" without the exact line and a concrete rewrite
in `fix` is not a finding. The packet carries the document critic's bar
from `$KIT/references/bar.md`: only critical findings block, and a design
risk becomes an edge case in a story's test intent.

## 3. Verify, reconcile, refine

Spawn a verifier only for each report that needs one, on its assigned
verifier model, with `$SDLC packet <round> v-<instance>` and the same
one-line prompt. Run `$SDLC reconcile <round>`, and follow `loop.md`, which
says which reports need a verifier.

On REWORK, run `$SDLC new-round <run>`, make the smallest edit to the spec
files that resolves each open item in the previous round's `OPEN.md`, record
the change in a `CHANGES/` record, then snapshot and critique again. Add no
mechanism to answer a finding.

The round reads a frozen copy of the spec, so editing while critics run is
safe, but the edit belongs to the next round.

On NEEDS_USER, which only a BLOCKED report causes now, set the epic to
`blocked`, add its `BLOCKED.md` entry with the exact question, and return to
`sdlc` so other epics continue.

## 4. Advance

On COMPLETE, run `$SDLC set <epic> status=clean` and return to `sdlc`.
