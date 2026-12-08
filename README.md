# SDLC skill pack

Skills that take an AI coding agent through one project, from orientation
to commit, with as little supervision as possible. Tests are written before
code by a separate agent. Every change is reviewed by parallel critics on a
frozen snapshot. Every finding that can block is checked by an independent
verifier.
Disputes go to an arbiter instead of the user. Bookkeeping that needs no
judgment is done by one script, so agents cannot get hashes, ids, paths,
or verdicts wrong.

## Install

Copy every skill directory into one skills directory:

```
cp -r sdlc sdlc-orient sdlc-review sdlc-spec sdlc-spec-review \
      sdlc-gates sdlc-task sdlc-commit sdlc-close sdlc-pr sdlc-research \
      sdlc-babysit ~/.config/kage/skills/
python3 ~/.config/kage/skills/sdlc/bin/sdlc check-install ~/.config/kage/skills
```

All skills must be siblings. The `sdlc` directory holds the orchestrator
skill, the shared references, the phase docs in `sdlc/phases/`, the
templates, and the `bin/sdlc` script. Each skill's `SKILL.md` is a two
sentence stub that points at its phase doc in `sdlc/phases/`, and
`sdlc status` prints that doc as the `doc:` line for the current phase. The
script needs Python 3.11 or newer and PyYAML.

## Guide

`docs/guide.typ` is the full user guide: concepts, configuration, a
workflow for each common situation, a command reference, and
troubleshooting. Build the PDF with:

```
typst compile docs/guide.typ
```

## Quickstart

Invoke the `sdlc` skill in the project with your request. It runs
`sdlc init`, writes the brief, maps the repository, derives the gate
commands, and keeps going until the work is done. It never waits on a
reversible question. Each assumption it makes goes to `.sdlc/QUESTIONS.md`
for you to answer whenever you look. With jj, independent tasks run at
once in their own workspaces.

You can also invoke a phase skill directly. `sdlc-review` on its own runs a
full review in review mode and stops: it writes `.sdlc/review/`, an index
plus one file per area, and changes nothing. To fix what it found, switch
to audit mode. To start the next piece of work after `done`, run
`sdlc new-cycle --mode <mode>`.

For a change small enough for one task, use quick mode. Run
`sdlc init --mode quick`, write the brief, and the agent runs
`sdlc quick --subject "<commit subject>" [--file <glob>]... [--risk low]`.
It writes a one task spec from the brief and skips the orientation, the
spec review, and the close run.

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

## What the script does

`sdlc/bin/sdlc` does the bookkeeping between phases:

- `sdlc packet <round> <instance>` writes one child's packet file. The
  child's prompt is one line that names the file.
- `sdlc usage <round> <instance> --in N --out N --cache-read N` records a
  spawn's tokens. `sdlc usage` prints one round's totals, or the whole
  cycle's per run kind and role.
- `sdlc handoff --notes "..."` writes `.sdlc/HANDOFF.md` from status after
  every phase and task. The file is script written, so it needs no lint.
- `sdlc status` prints the target round's progress: `run:`, `gates:`,
  `reports:`, `verifiers:`, `verdict:`, and how long each missing report
  has been waiting. It counts the open questions in `.sdlc/QUESTIONS.md`.
  `[run] confirm_commands = true` makes the configure phase ask you once
  about the gate commands.
- `sdlc reconcile` writes `OPEN.md` beside `RECONCILED.md`, the short list
  of open items that children read instead of the full verdict. An
  arbiter's question about intent goes to `QUESTIONS.md` with the
  assumption the run proceeds on. `--drop <instance>` goes on without an
  instance that failed twice.
- `sdlc snapshot` copies the subject files into the round and, from
  round 2, writes `delta.patch`, the change since the previous round. Spec
  and dossier reviews get the same frozen copies. After critics have
  reported once, it spawns only the instances with open items plus one
  delta reviewer.
- `sdlc packet` puts the review bar from `sdlc/references/bar.md` in every
  child's packet.
- `sdlc new-run T --task <id> --workspace` runs a task in its own jj
  workspace, and `sdlc record-commit` lands it. Status lists the tasks that
  may run at once under `[harness] parallel_tasks`.
- `sdlc new-cycle` keeps `orientation/` when the cycle committed code and
  writes `orientation/stale.json`, so `sdlc new-run O --since <rev>`
  refreshes only the files the changes touched.
- `sdlc retro` writes `.sdlc/retro/DATA.md` with the cycle's numbers for
  the retro author.
- `sdlc pr-status <draft> [--comments]` runs `[pr] status` or
  `[pr] comments` for a published draft into a log. The `babysit` phase
  triages each new log.
- `sdlc set <task> status=dropped` abandons a task. It never runs and
  never blocks the cycle.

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
| `sdlc-babysit` | Triage of a published PR's new status and comment logs. | fix tasks, `REPLIES.md` |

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
- **Proof on a finding.** A finding may carry `proof`: a command and its
  output that demonstrate it. The verifier runs the command from the
  project root and compares the output before confirming.
- **Two loop types.** Research loops (orientation, review) end when every
  finding is confirmed or refuted. Fix loops (spec review, task, close) end
  when no confirmed finding at a `block_on` severity remains. Nits never
  block. They go to follow-ups and are triaged when the epic closes. A
  report whose findings all sit below `block_on` needs no verifier: its
  findings become follow-ups marked `unverified`.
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
  doing nothing. Three architects draft the plan and a judge grafts the
  best parts. A phased roadmap has exit and kill criteria, and critics
  attack the plan. The agent takes the recommendation unless
  `[research] decide = "user"`.
- **Converging reviews.** A blocking finding must show its failure with a
  `scenario` or a `proof`. Rework rounds review the fix and its delta, not
  the whole subject again. Specs and dossiers block on critical findings
  only. When rounds run out, only critical items park the work.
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
