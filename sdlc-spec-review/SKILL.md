---
name: sdlc-spec-review
description: >
  Critique one epic's spec with parallel spec critics and independent
  verifiers, edit the spec between rounds until no blocking finding remains,
  then mark the epic clean. Use after sdlc-spec and before implementation.
---

# Spec review

Review documents, not code. The spec must be buildable and testable without
guesswork.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for every round.

## 1. Start

1. Read `.sdlc/config.toml`, `.sdlc/BRIEF.md`, the source review if any, the
   epic directory, and `$KIT/references/{loop,schema,roles,templates}.md`.
2. Run `$SDLC set <epic> status=review`.
3. Run `$SDLC new-run S --epic <epic>`, then `$SDLC snapshot <round>`. The
   snapshot covers the epic's spec files and `INDEX.md`, so citations into
   them are checked like code.

## 2. Critique in parallel

Spawn one critic per instance in `roles.txt` at once, with its assigned
model. Each writes `<round>/<instance>.md` with kind `critic`.

- `spec-logic`: contradictions, ambiguity, behavior that cannot happen, and
  plans that work around a defect instead of fixing its cause.
- `spec-coverage`: every source item and acceptance id has an owner.
- `spec-testability`: every criterion is observable, and every test_first
  task has an Interface the tests can use.
- `spec-consistency`: naming, paths, links, scopes that miss files a real
  change needs, dependency order, cross-story conflicts.

A finding that says "unclear" without the exact line and a concrete rewrite
in `fix` is not a finding.

## 3. Verify, reconcile, refine

Spawn verifiers, run `$SDLC reconcile <round>`, and follow `loop.md`.

On REWORK, run `$SDLC new-round <run>`, edit the spec files yourself to
resolve every open item, record the change in a `CHANGES/` record, then
snapshot and critique again.

On NEEDS_USER, the question is about intent. Set the epic to `blocked`, add
its `BLOCKED.md` entry with the exact question, and return to `sdlc` so
other epics continue.

## 4. Advance

On COMPLETE, run `$SDLC set <epic> status=clean`, update
`.sdlc/HANDOFF.md`, and return to `sdlc`.
