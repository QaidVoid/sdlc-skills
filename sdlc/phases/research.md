# Research a decision

Runs in research mode before a big decision is made, such as rewriting a
large project in another language, replacing it module by module, or
whether to change anything at all.

Big changes fail in two ways: they deliver no value, or they are too large
to finish. This skill answers both before any work starts. The output is a
decision made from evidence, not an implementation. The agent makes it
unless `[research] decide = "user"`.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.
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
2. For every explorer instance in `roles.txt`, run
   `$SDLC packet <round> <instance>`, then spawn it on its assigned model with
   a prompt of one line that names the packet path and says to do what it
   says. The explorers are `surveyor`, `prior-art`, `demand`, `valuer`, and
   `skeptic`. Findings cite `path:line`, or a URL for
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

## 4. Write the dossier in an arena

One draft locks in its first shape, and critique rounds then polish the
wrong plan. Draft several and pick instead.

1. Spawn three `decision-architect` agents at once on the `author` model,
   each with the evidence, the spike reports, and its own output folder
   `.sdlc/research/candidates/<n>/`. Each writes `OPTIONS.md` and
   `ROADMAP.md` there, plus a short note naming the alternatives it
   rejected. When the question has one obvious answer, spawn one and write
   straight to `.sdlc/research/`.
2. Write a rubric of three to six criteria in `DECISIONS.md` before reading
   the candidates, such as value tied to evidence, honest cost ranges,
   phases that stand alone, and kill criteria that can be measured.
3. Spawn one `decision-judge` on the `author` model, on a different model
   from the candidates when the harness allows. It scores each candidate on
   the rubric, picks a base, grafts the one or two strongest parts of the
   others into it, and writes the result to `.sdlc/research/OPTIONS.md` and
   `ROADMAP.md`. When the candidates agree, it keeps the shared shape and
   says so. When they diverge wildly, the brief was unclear. Sharpen it
   and run the arena again.
4. Record the base, the grafts, and the scores in `DECISIONS.md`.

The dossier follows the templates in `$KIT/references/templates.md`.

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
and Kill criteria that show the plan should stop or change. Phases state
outcomes and measurable criteria. Mechanism, such as a protocol or a data
structure, belongs to the specs and the code that later cycles write, where
tests can prove it.

Run `$SDLC status` until it lists no dossier problems.

## 5. Attack the dossier

Run `$SDLC new-run D`, then follow `loop.md`. The `skeptic`, `valuer`, and
`adversary` critics look for value that is assumed, cost that is
optimistic, risks without mitigation, and phases that deliver nothing on
their own. Only critical findings block, for at most `doc_rounds_max`
rounds. A design risk becomes a kill criterion or a risk line, never new
mechanism. On REWORK, make the smallest edit that resolves each open item
and start the next round. Editing the dossier after it completes sends
status back to `dossier-review`.

## 6. Decide

By default the agent decides. Take the recommended option, or the
shortlist's top entries, and record it in `.sdlc/research/DECISION.md` from
the template with `decided_by: agent`. Add an entry to `DECISIONS.md` with
the confidence and the main risk, and one to `.sdlc/QUESTIONS.md` that
names the choice, so the user can overrule it later.

With `[research] decide = "user"`, present the decision in a few lines
instead: the question, the options with value, cost, and first value, the
recommendation and its confidence, and the main risk. Ask which option to
take, and record the answer with `decided_by: user`.

The `mode` is the one that starts phase 1: `rewrite`, `build`, `audit`, or
`none` to do nothing.

When status says `done`, run `$SDLC tmp --clean`. When the brief asked for
the work as well as the decision, run `$SDLC new-cycle --mode <mode>` and
write the brief for phase 1 of the roadmap. `research/` stays in place
across cycles. After each later cycle, check the roadmap's exit and kill
criteria, record the result in `DECISIONS.md`, and continue with the next
phase unless a kill criterion fired.
