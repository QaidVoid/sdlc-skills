# SDLC skill pack

Skills that take an AI coding agent through one project, from orientation
to commit, with as little supervision as possible. Tests are written before
code by a separate agent. Every change is reviewed by parallel critics on a
frozen snapshot. Every finding is checked by an independent verifier.
Disputes go to an arbiter instead of the user. Bookkeeping that needs no
judgment is done by one script, so agents cannot get hashes, ids, paths,
or verdicts wrong.

## Install

Copy every skill directory into one skills directory:

```
cp -r sdlc sdlc-orient sdlc-review sdlc-spec sdlc-spec-review \
      sdlc-gates sdlc-task sdlc-commit sdlc-close sdlc-pr sdlc-research \
      ~/.config/kage/skills/
python3 ~/.config/kage/skills/sdlc/bin/sdlc check-install ~/.config/kage/skills
```

All skills must be siblings. The `sdlc` directory holds the orchestrator
skill, the shared references, the phase docs in `sdlc/phases/`, the
templates, and the `bin/sdlc` script. The script needs Python 3.11 or newer
and PyYAML.

## Guide

`docs/guide.typ` is the full user guide: concepts, configuration, a
workflow for each common situation, a command reference, and
troubleshooting. Build the PDF with:

```
typst compile docs/guide.typ
```

## Quickstart

Invoke the `sdlc` skill in the project with your request. It runs
`sdlc init`, writes the brief, maps the repository, proposes the gate
commands once for confirmation, and then keeps going until the work is done
or only you can unblock it.

You can also invoke a phase skill directly. `sdlc-review` on its own runs a
full review in review mode and stops: it writes `.sdlc/review/`, an index
plus one file per area, and changes nothing. To fix what it found, switch
to audit mode. To start the next piece of work after `done`, run
`sdlc new-cycle --mode <mode>`.

## Folders of repositories

`sdlc init --workspace` in a folder of repositories sets up every
repository at once. One prompt in the folder then runs each repository's
cycle through repository orchestrators, several at a time, and finishes
with a folder-level pass over what crosses repositories.

## Project state

Everything lives in `<project>/.sdlc/`. Its own `.gitignore` holds `*`, so
jj and git never track it and no project file changes to ignore it. The
layout is in `sdlc/references/layout.md`. Scratch files also stay there,
in `.sdlc/tmp/`: agents and commands never write to `/tmp`.

## Phases

`sdlc status` derives the phase from the state files and prints the next
action.

| Skill | Purpose | Output |
| --- | --- | --- |
| `sdlc` | Entry point. Initializes, resumes, sequences phases. | `.sdlc/HANDOFF.md` |
| `sdlc-orient` | Cited repository map from verified scout claims. | `.sdlc/orientation/` |
| `sdlc-review` | Deep review in audit mode or on request. | `.sdlc/review/` |
| `sdlc-research` | Evidence, spikes, options, and a roadmap for a big decision. | `.sdlc/research/` |
| `sdlc-spec` | Epics, stories, and tasks with scope, interface, risk, and dependencies. | `.sdlc/specs/` |
| `sdlc-spec-review` | Spec critics per epic until no blocking finding remains. | epic status `clean` |
| `sdlc-gates` | Baseline run of every gate command. Pre-existing failures become advisory. | `.sdlc/VERIFY.md` |
| `sdlc-task` | Failing tests first, then build, then risk-tiered critics until clean. | code, reports |
| `sdlc-commit` | One semantic commit after the mechanical gate. | commit, `VERIFICATION.md` |
| `sdlc-close` | Follow-up triage and a review of the epic's whole diff. | epic status `done` |
| `sdlc-pr` | Local PR draft. Publishes only on an explicit request. | `.sdlc/pr/` |

## How quality is enforced

- **Independent test oracle.** A test author who never sees the
  implementation writes tests from the acceptance criteria. They must fail
  before the build. They are frozen, and only an arbiter ruling can change
  them.
- **Frozen snapshots.** Critics review a hashed snapshot taken after the
  build. A finding must quote the exact line. The commit gate refuses
  anything that differs from that snapshot.
- **Receipts, not claims.** Commands run through `sdlc run`, which writes
  the log and a receipt with the exit code and log hash. A report cannot
  claim a pass the receipt does not show.
- **Two loop types.** Research loops (orientation, review) end when every
  finding is confirmed or refuted. Fix loops (spec review, task, close) end
  when no confirmed finding at a `block_on` severity remains. Nits never
  block. They go to follow-ups and are triaged when the epic closes.
- **Arbiter.** Uncertain verdicts, repeated findings, and builder disputes
  get one final ruling. Only questions of intent reach the user.
- **Model ensembles.** List several models for `critic` and every critic
  role runs once per model. Each report is verified by a different model
  than the one that wrote it. Builder, test author, and arbiter lists
  rotate by round.
- **Risk tiers.** Low-risk tasks get four critics, including `design`,
  which rejects patches and unearned limitations. Higher tiers add `perf`,
  integration, an adversary, and for high risk, security.
- **Epic close.** A whole-epic review catches breakage between tasks and
  checks every acceptance criterion, including the global ones.
- **Plain writing.** `sdlc/references/style.md` sets the writing rules for
  every agent. The validator rejects filler phrases, vague words, dashes,
  and overlong fields in every report, and `sdlc lint-prose` checks every
  document the orchestrator writes.
- **Documentation sites.** With `[docs] site = "vitepress"`, the spec plans
  a VitePress site in `docs/` with its own identity: palette, fonts, a
  hand-drawn SVG logo, a custom home page, and a signature component.
  Every code example on it is verified. See
  `sdlc/references/docs-site.md`.
- **Research before big changes.** `research` mode decides whether and how
  to make a large change, such as rewriting a big project, before any work
  starts. Explorers gather verified evidence, spikes port one representative
  module to measure the real cost, and every option is compared against
  doing nothing. A phased roadmap has exit and kill criteria, critics attack
  the plan, and the user decides.
- **Migrations.** `rewrite` mode covers a new language or framework, such
  as Go to Rust or GPUI to egui. A migration plan maps every observable
  behavior of the original to a fate, and `status` blocks until each one is
  owned or dropped with a reason. Parity tests take their expected outputs
  from the original, and a `parity` critic checks them. See
  `sdlc/references/migration.md`.
- **Performance ambition.** Every brief states performance targets. A
  rewrite sets stretch targets against the original and plans designs in
  `specs/PERF.md`. A target is missed only with a floor proof.
- **Flaky and mutation checks.** New tests rerun `flaky_runs` times. An
  optional `mutate` command gives the tests critic hard evidence.

## Rules the pack enforces

- Detect the VCS with `jj root` first, then git. Never mix the two.
- Agents never push or publish. The PR skill hands you the command to run.
- With `sdlc notary` running outside the agent's sandbox, every receipt is
  signed, so an agent cannot fake a passing gate.
- One semantic commit per task, at most 68 characters, no spec ids.
- The engineering standard in `sdlc/references/gates.md`. Fix causes, not
  symptoms. Claim a limitation only with the constraint behind it. Design
  for the long term without speculative layers. Watch performance and
  size. Comments explain why, never what.
- Dependencies only through the package manager, recorded by
  `sdlc run --dep`, and vetted by the `supply` critic.

## Tests

```
python3 -m unittest discover -s tests -v
```

The tests drive `sdlc/bin/sdlc` end to end in throwaway jj and git
repositories.

## License

Licensed under either of [Apache License, Version 2.0](LICENSE-APACHE) or [MIT license](LICENSE-MIT) at your option.
