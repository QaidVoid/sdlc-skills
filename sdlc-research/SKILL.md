---
name: sdlc-research
description: >
  Research a big decision before committing to it, such as rewriting a large
  project in another language, replacing it module by module, or whether to
  change anything at all. Gathers verified evidence, runs spikes that port a
  representative piece, compares options against doing nothing, writes a
  phased roadmap with kill criteria, and has critics attack it. Ends with a
  decision by the user. Changes no code.
---

# Research a decision

Big changes fail in two ways: they deliver no value, or they are too large
to finish. This skill answers both before any work starts. The output is a
decision the user makes from evidence, not an implementation.

`$KIT` is the `sdlc` skill directory, a sibling of this one, and is recorded
in `.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
Follow `$KIT/references/loop.md` for every round.

On a project without `.sdlc/`, run `$SDLC init --mode research`. Run
`$SDLC status` after every step. Its phase tells you where you are: `brief`,
`orient`, `explore`, `dossier`, `dossier-review`, `decide`, then `done`.

## 1. Frame the question

Write the brief as the decision to make, not as work to do.

- Need: the decision, such as "rewrite LLVM's optimizer in Rust, replace it
  pass by pass, or leave it", or "which features should this project add
  next". For the second kind, every candidate feature is an option.
- Why now: what problem would justify the change.
- Acceptance: what a good answer contains, such as "each option compared on
  value, cost, risk, and time to first value".
- Performance targets and Known constraints: as for any brief.

Then let `sdlc-orient` map the project. On a very large tree, the scouts
map the top-level structure and the area the decision touches.

## 2. Explore

1. Run `$SDLC new-run E` with `--subject <paths>` when only part of the tree
   matters, then `$SDLC snapshot <round>`.
2. Spawn every explorer instance in `roles.txt`: `surveyor`, `prior-art`,
   `demand`, `valuer`, `skeptic`. Findings cite `path:line`, or a URL for
   outside facts such as an earlier rewrite attempt, an upstream plan, or a
   user's request in the issue tracker. Numbers come
   from commands the explorer ran, quoted with their output.
3. Verify, reconcile, and arbitrate as in `loop.md`.
4. Run `$SDLC review-report` with the final round of every explore run. It
   writes `.sdlc/research/evidence/`.
   Replace the Summary placeholder in its `INDEX.md`.

## 3. Spike the promising options

For each option that could be recommended, prove the cost with a spike
before estimating it. Skip spikes only for options that need no new code,
such as doing nothing.

1. Run `$SDLC spike <name>` for a disposable checkout under `.sdlc/tmp/`.
2. Spawn a `prototyper` on the `prototyper` model, with the checkout path. It ports one representative
   module, chosen so that the result says something about the whole: a hot
   path, a module with typical coupling, or the hardest interop boundary.
3. It writes `.sdlc/research/spikes/<name>.md`: what it ported, how long it
   took in agent steps and lines, the measured speed against the original,
   which existing tests pass, and the friction it hit. Every number shows the
   command that produced it.
4. Run `$SDLC spike <name> --drop`. The spike is evidence, never code to
   keep.

## 4. Write the dossier

Spawn a `decision-architect` on the `author` model, with the evidence and
the spike reports. It
writes two files from `$KIT/references/templates.md`.

`.sdlc/research/OPTIONS.md` compares the options. Always include doing
nothing as the baseline. Consider at least:

- a full rewrite,
- replacing one module at a time behind stable boundaries,
- rewriting only the riskiest or hottest parts,
- improving the current code in place,
- doing nothing.

Every option states its Value, Cost, Risk, Reversibility, First value, and
Evidence. Cost is a range with its basis: the surveyor's size numbers times
the spike's measured rate. Value is tied to findings, never asserted. The
Recommendation names one option, says why, and states the confidence. When
the question is which features or improvements to take, it ranks a
shortlist instead, and each roadmap phase says which options it Ships.

`.sdlc/research/ROADMAP.md` splits the recommended option into phases.
Each phase Delivers value on its own, so stopping after any phase still
leaves the project better off. Each has Exit criteria that show it worked
and Kill criteria that show the plan should stop or change.

Run `$SDLC status` until it lists no dossier problems.

## 5. Attack the dossier

Run `$SDLC new-run D`, then follow `loop.md`. The `skeptic`, `valuer`, and
`adversary` critics look for value that is assumed, cost that is
optimistic, risks without mitigation, and phases that deliver nothing on
their own. On REWORK, edit the dossier yourself and start the next round.
Editing the dossier after it completes sends status back to
`dossier-review`.

## 6. Decide

Present the decision to the user in a few lines: the question, the options
with value, cost, and first value, the recommendation and its confidence,
and the main risk. Ask which option to take, or which options from a shortlist. Never choose
for them.

Record their answer in `.sdlc/research/DECISION.md` from the template,
with `decided_by: user`, and add an entry to `DECISIONS.md`. The `mode` is
the one that starts phase 1: `rewrite`, `build`, `audit`, or `none` when the
user chose to do nothing.

When status says `done`, run `$SDLC tmp --clean`. If the user wants to
start, run `$SDLC new-cycle --mode <mode>` and write the brief for phase 1
of the roadmap. `research/` stays in place across cycles. After each later
cycle, check the roadmap's exit and kill criteria with the user before the
next phase.
