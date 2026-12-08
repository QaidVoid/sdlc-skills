# File templates

Fill every `<...>` field. `sdlc status` treats a leftover placeholder line in
the brief or a task as unfinished. Never put a spec, story, task, or
acceptance id into source code or commit messages.

`VERIFY.md`, `RECONCILED.md`, `VERIFICATION.md`, receipts, and snapshots are
written by `sdlc`. They have no template here.

## .sdlc/BRIEF.md

`sdlc init` copies `$KIT/templates/BRIEF.md`. Keep its sections: Need, Why
now, Non-goals, Acceptance, Performance targets, Known constraints.

## .sdlc/specs/INDEX.md

```markdown
---
schema: sdlc-spec/2
mode: build
---

# <Spec title>

## Need

<One paragraph from the brief, or from the review in audit mode.>

## Non-goals

- <Excluded work.>

## Global acceptance criteria

- AC-G01: <Observable criterion, checked when the last epic closes.>

## Change records

- specs/CHANGES/C0001-<slug>.md

## Epics

| Epic | Outcome | Stories |
| --- | --- | --- |
| E01 | <Outcome.> | E01-S01, E01-S02 |
```

## .sdlc/specs/PERF.md

Required in rewrite mode, and whenever the brief sets performance targets.
`sdlc status` checks that every section below has content.

```markdown
---
schema: sdlc-perf/1
---

# Performance plan

## Workloads

| Workload | Input | Command |
| --- | --- | --- |
| <name> | <size and shape> | `<bench command or flag>` |

## Reference

| Workload | Reference | Measured how |
| --- | --- | --- |
| <name> | <number with unit> | <tool, machine, runs> |

## Targets

| Workload | Target | Stretch |
| --- | --- | --- |
| <name> | <number> | <number many times better> |

## Designs considered

- <Design>: <idea>, estimated <gain>, cost <cost>, <chosen or rejected and why>.

## Chosen design

<The design, why it can reach the stretch target, and where it lives in the
code.>

## Floor

<Lower bound per workload and how it was derived, such as bytes over memory
bandwidth or the minimum system calls.>
```

## .sdlc/research/OPTIONS.md

Written by the `decision-architect` in research mode. `sdlc status` checks
the sections, the do-nothing baseline, and every option's fields.

```markdown
---
schema: sdlc-options/1
---

# Options

## Question

<The decision, in one or two sentences.>

## Option: Do nothing

- **Value:** <What staying as is keeps, and what it costs over time.>
- **Cost:** <Usually none now. Name the ongoing cost.>
- **Risk:** <What gets worse if nothing changes.>
- **Reversibility:** <Fully reversible.>
- **First value:** <None, or the value of the time saved.>
- **Evidence:** <Finding keys and spike names.>

## Option: <Name>

- **Value:** <What it buys, tied to findings.>
- **Cost:** <A range, with its basis: size numbers times the spike's rate.>
- **Risk:** <What could sink it, and the mitigation.>
- **Reversibility:** <How far in it can still be undone.>
- **First value:** <When the first useful result lands.>
- **Evidence:** <Finding keys and spike names.>

## Recommendation

<One option, why, and the confidence. For a question about which features or
improvements to take, a ranked shortlist of options instead, with the
reason for each rank.>
```

## .sdlc/research/ROADMAP.md

```markdown
---
schema: sdlc-roadmap/1
---

# Roadmap: <recommendation>

## Phase 1: <name>

- **Ships:** <The options this phase delivers, when the recommendation is a
  shortlist. Omit for a single option.>
- **Delivers:** <Value that stands on its own if the plan stops here.>
- **Exit criteria:** <Measured results that show the phase worked.>
- **Kill criteria:** <Results that mean stop or change course.>
```

## .sdlc/research/DECISION.md

Written by the orchestrator. `decided_by` is `agent` when it took the
recommendation, or `user` when the user chose. With `[research] decide =
"user"` only `user` is accepted.

```markdown
---
schema: sdlc-decision/1
option: <option name from OPTIONS.md, or a list of names for a shortlist>
mode: rewrite
decided_by: agent
decided: <date read from the machine>
---

# Decision

<The choice and its reasons, and the scope of phase 1.>
```

## .sdlc/research/spikes/<name>.md

```markdown
# Spike: <name>

## What was ported
## Effort
## Measurements
## Tests that pass
## Friction
```

Every number shows the command that produced it.

## .sdlc/specs/migration/

Required in rewrite mode. Follow `$KIT/references/migration.md`. `sdlc
status` checks every section of `INDEX.md` and every inventory row.

```
specs/migration/
  INDEX.md              strategy, translation map, parity, cutover
  inventory/<area>.md   one inventory table per area, such as a tool or module
```

`INDEX.md`:

```markdown
---
schema: sdlc-migration/2
---

# Migration plan

## Strategy

<Replace in steps or at once, why, where the original lives, and the port
order.>

## Translation map

| Source | Target |
| --- | --- |
| <source concept> | <target concept and why> |

## Parity

<How fixtures are recorded from the original, side-by-side runs, generated
inputs, and screens.>

## Cutover

<The switch, the rollback, and what gets deleted.>
```

`inventory/<area>.md`:

```markdown
# <Area>

| ID | Item | Kind | Fate | Note |
| --- | --- | --- | --- | --- |
| INV-001 | <observable behavior> | <command, flag, endpoint, screen> | port | |
| INV-002 | <observable behavior> | <kind> | drop | <reason> |
```

Ids are unique across all inventory files.

## .sdlc/specs/DOCS.md

Required when `[docs] site = "vitepress"`. Follow `$KIT/references/docs-site.md`.

```markdown
---
schema: sdlc-docs/1
---

# Documentation plan

## Identity

<The one idea, as a material or metaphor, in two to four sentences.>

## Palette

<Light and dark neutrals, the accent, and supporting colors, as hex values
with the role of each.>

## Typography

<Display, body, and monospace fonts from Fontsource, and why they fit.>

## Logo

<What the SVG draws and how it reads at 16 pixels.>

## Signature component

<What it shows, how it moves, and its reduced-motion behavior.>

## Site map

<Every page under guide/, reference/, and internals/, one line each.>

## Verification

<How examples are checked: the check package or the verify script, and the
markers used.>
```

## .sdlc/specs/CHANGES/C<NNNN>-<slug>.md

```markdown
# C0001 <What changed in the spec>

Source: <brief, review run, close run, or builder discovery>

## Accepted

- <Item and where it lands.>

## Rejected or deferred

- <Item and why.>
```

In audit mode, each story lists the review finding keys it resolves in
`source_findings`. `sdlc status` checks that every confirmed finding at a
`block_on` severity has a story, or a deferral with a reason in a change
record, so no hand-kept traceability table is needed.

## .sdlc/specs/E<NN>-<slug>/EPIC.md

```markdown
---
schema: sdlc-epic/2
id: E01
status: draft
base_rev: ""
---

# E01 <Epic title>

## Outcome

<What becomes true after this epic.>

## Boundaries

- In scope: <Capability.>
- Out of scope: <Capability.>

## Stories

| Story | Behavior | Acceptance |
| --- | --- | --- |
| E01-S01 | <Behavior.> | AC-01, AC-02 |
```

## .sdlc/specs/E<NN>-<slug>/STORY-<NN>-<slug>.md

```markdown
---
schema: sdlc-story/2
id: E01-S01
epic: E01
source_findings: []
---

# E01-S01 <Story title>

## Behavior

<One user-observable behavior.>

## Acceptance criteria

- AC-01: <Observable and testable statement.>

## Affected modules

- <Path from the orientation module table.>

## Test intent

- <What must be proven, including edge cases and failure modes.>

## Tasks

- E01-T01
```

## .sdlc/specs/E<NN>-<slug>/TASK-<NN>-<slug>.md

```markdown
---
schema: sdlc-task/2
id: E01-T01
epic: E01
story: E01-S01
status: queued
area: code
risk: medium
test_first: true
depends_on: []
ports: []
commit: ""
---

# E01-T01 <Task title>

## Goal

<One sentence.>

## Covers

- AC-01

## Interface

<Signatures, CLI flags, endpoints, or file formats the tests may rely on.
Write "none" when test_first is false.>

## Files in scope

- <path, glob, or directory/>

## Tests in scope

- <test path or glob. The test author writes only here.>

## Steps

1. <Verb-first step.>

## Commit subject

<type>(<scope>): <imperative fact, at most 68 characters>
```

`ports` lists the inventory ids from `specs/migration/inventory/` that the task
implements, in rewrite mode. A task with ports needs `test_first: true`.

`area` is `code` or `docs`. A `docs` task builds the documentation site and
takes its critics from `[review] docs_critics`. Otherwise risk picks the
critic tier in `[review.task_critics]`.

- `low`: local change, no new behavior at a trust boundary, easy to revert.
- `medium`: new behavior or a changed contract.
- `high`: security, data integrity, concurrency, migrations, money, or a
  public API.

Set `test_first: false` only for tasks with no behavior change: docs,
pure refactors already covered by tests, build or CI config.

## .sdlc/orientation/

The map is a directory, so an agent loads only the parts its work touches.

```
orientation/
  INDEX.md          what the project is, the module table, commands, glossary, open questions
  journeys.md       the two or three journeys that matter most
  risks.md          trust boundaries, global state, fragile invariants
  modules/<name>.md one file per major module
```

`INDEX.md`:

```markdown
---
schema: sdlc-orientation/3
run: O0001-orientation
revision: <revision from the run's snapshot>
---

# Orientation

## What the project is
## Modules

| Module | Role | Entry file | Notes |
| --- | --- | --- | --- |
| <path> | <one line> | <path> | [modules/<name>.md](modules/<name>.md) |

## Commands
## Glossary
## Open questions
```

A module gets its own file when there is more to say than one table row:
its layout, entry points, state, and how it talks to its neighbors. On a
large tree that is most modules. Every structural claim cites `path:line`
from a confirmed finding. Journeys are step chains with a citation at each
hop. Commands are copied exactly from confirmed `toolsmith` findings.

## .sdlc/review/

`sdlc review-report` writes the whole directory from the final rounds of
one or more completed review runs. With several runs, finding keys carry the
run id, such as `R0002-identity/sentinel#F001`, and stories use those keys
in `source_findings`. The orchestrator writes only the Summary section of `INDEX.md`:
three to six sentences on the overall state, the riskiest areas, and what
to fix first. Write no praise.

## .sdlc/HANDOFF.md

`sdlc handoff` renders this template with the project root, the kit path,
the date, the last round, the next action from status, and its `--notes`
values. Never write the file by hand.

```markdown
---
schema: sdlc-handoff/2
project_root: <absolute path>
kit: <absolute $KIT path>
date: <date read from the machine>
---

# Handoff

## Last action

<What finished, with report paths.>

## Next action

<What `sdlc status` says next, plus anything it cannot know.>

## Notes

- <Context the next session needs. Keep it short.>
```

## .sdlc/DECISIONS.md entry

```markdown
## D001 <Short title>

- when: <date read from the machine>
- phase: <phase and target>
- decision: <What was chosen.>
- why: <Reason and the alternative rejected.>
- undo: <How to reverse it.>
```

## .sdlc/BLOCKED.md entry

Use `## project` only when nothing at all can proceed. Otherwise name the
parked task or epic.

```markdown
## E01-T03

- since: <date read from the machine>
- reason: <What stopped it, with the RECONCILED.md path.>
- needs: <The decision or input only the user can give.>
- restore: <The restore command printed by sdlc park, for a task.>
```

## .sdlc/pr/PR-<scope>.md

```markdown
---
schema: sdlc-pr/2
status: draft
tasks: [E01-T01]
epics: []
url: ""
---

# <Title from the commit subjects>

## What and why
## Commits
## Test plan
## Remaining risk
```

## .sdlc/retro/RETRO.md

The retro author writes this file from `.sdlc/retro/DATA.md`,
`.sdlc/FOLLOWUPS.md`, `.sdlc/DECISIONS.md`, and `.sdlc/BLOCKED.md`.

```markdown
# Cycle <NNN> retro

## Summary

<What the cycle set out to do and what it delivered.>

## What worked

<Practices to keep, with the numbers that show it.>

## What cost the most

<Rework, refuted findings, reruns, and the follow-ups that piled up.>

## Changes for the next cycle

<Few, concrete, and checkable.>
```
