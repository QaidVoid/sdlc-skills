# Artifact layout and state

All state lives in `<root>/.sdlc/`. In a workspace, a folder of
repositories, the folder has its own `.sdlc/` with a `[workspace]` section
in its config, and every repository has its own `.sdlc/` as well. Its `.gitignore` holds `*`, so neither
jj nor git ever tracks it and no project file is edited to ignore it.
`sdlc init` writes that `.gitignore` before anything else, so jj's automatic
snapshot never sees the rest.

## Layout

```
<project>/
  .sdlc/
    .gitignore              *
    config.toml             project configuration
    BRIEF.md                the current request
    HANDOFF.md              notes for the next session, written by sdlc handoff
    orientation/            repository map: INDEX.md, journeys.md, risks.md, modules/
      stale.json            marks the map stale for a revision, written by sdlc new-cycle
    review/                 latest deep review: INDEX.md plus one file per area
    research/               research mode: evidence/, spikes/, candidates/, OPTIONS.md, ROADMAP.md, DECISION.md
    cycle.json              cycle number and the first epic id it may use
    archive/NNN/            finished cycles, moved here by sdlc new-cycle
    VERIFY.md               baseline gate results, written by sdlc gates
    DECISIONS.md            choices made without asking, for async review
    FOLLOWUPS.md            non-blocking findings, appended by reconcile
    QUESTIONS.md            questions the run went past, each with the assumption it runs on
    ws/<task>/              a parallel task's jj workspace, removed when the task lands
    land.lock               held while a parallel task lands its commit
    BLOCKED.md              parked work and what it needs
    gates/                  baseline logs and receipts
    pr/PR-<scope>.md        local PR drafts
    tmp/                    scratch space: agent scratch dirs, command TMPDIR, gate checkouts
    runs/
      T0003-e01-t02/
        run.json
        round-01/
          test-author.md
          red/              failing test run before implementation
          tests.sha256      frozen test files
          deps/             dependency receipts
          builder.md
          snapshot.json     base revision, changes, hashes, frozen verdict settings
          subject.txt       files under review
          roles.txt         role instances to spawn
          assign.json       model and verifier model per instance
          <instance>.packet.md  what one child needs, written by sdlc packet
          diff.patch
          files/              a copy of each subject file, read by spec and dossier critics
          delta.patch         the change since the previous round, from round 2
          checks/           gate logs and receipts
          correctness@model-a.md        one per instance, or the plain role name
          verify/correctness@model-a.check.md
          arbiter.md
          RECONCILED.md
          OPEN.md           what reconcile left open, invalid, or missing
          dropped.txt       instances reconcile --drop left out after two failures
          usage.json        one entry per child spawn, appended by sdlc usage
        round-02/
    specs/
      INDEX.md
      CHANGES/C0001-<slug>.md
      E01-<slug>/
        EPIC.md
        STORY-01-<slug>.md
        TASK-01-<slug>.md
        TASK-01-<slug>.VERIFICATION.md
```

## IDs

Zero-padded and monotonic. Never reuse one.

| Kind | Pattern | Example |
| --- | --- | --- |
| Epic | `E<NN>` | `E01` |
| Story | `E<NN>-S<NN>`, file `STORY-<NN>-<slug>.md` | `E01-S02` |
| Task | `E<NN>-T<NN>`, file `TASK-<NN>-<slug>.md`, numbered per epic | `E01-T03` |
| Acceptance | `AC-<NN>` per story, `AC-G<NN>` global | `AC-01` |
| Run | `<kind><NNNN>-<slug>` | `T0003-e01-t02` |
| Round | `round-<NN>` | `round-01` |
| Finding | `F<NNN>` per report, `<instance>#F<NNN>` per round | `correctness@model-a#F001` |
| Change record | `C<NNNN>` | `C0001` |
| Decision | `D<NNN>` | `D004` |

Slugs are lowercase words joined by hyphens, at most five words.

## Write ownership

| Path | Writer |
| --- | --- |
| `runs/*/round-*/<instance>.md` | that role instance |
| `runs/*/round-*/verify/<instance>.check.md` | that instance's verifier |
| `runs/*/round-*/arbiter.md` | the arbiter |
| `run.json`, `snapshot.json`, `subject.txt`, `roles.txt`, `assign.json`, `diff.patch`, `<instance>.packet.md`, receipts, `RECONCILED.md`, `OPEN.md`, `usage.json`, `HANDOFF.md`, `VERIFY.md`, `*.VERIFICATION.md` | `sdlc` only |
| `FOLLOWUPS.md` | `sdlc reconcile` appends, the orchestrator marks triage, and `sdlc new-cycle` moves closed items to the archive |
| `QUESTIONS.md` | `sdlc reconcile` and the orchestrator append, and the orchestrator marks `- [x]` when the user answers |
| spec files during drafting | the drafting agent that owns that file |
| spec files after drafting | the orchestrator |
| `tmp/` | `sdlc tmp` hands out directories, and `sdlc tmp --clean` removes them |
| `review/` | `sdlc review-report`, except the Summary in `INDEX.md` |
| `cycle.json`, `archive/` | `sdlc new-cycle` |
| `BRIEF.md`, `orientation/`, `DECISIONS.md`, `BLOCKED.md`, `pr/` | the orchestrator |

Frontmatter state changes go through `sdlc set` or `sdlc park`, never a
hand edit.

## Task states

```
queued -> tests -> implementing -> reviewing -> clean -> committed
                                     any state -> blocked
                                     any state -> dropped
```

`tests` is skipped when `test_first` is false. At most one task is active
(`tests`, `implementing`, or `reviewing`). A `blocked` task is parked by
`sdlc park`, which moves its work out of the working copy and records
`parked` and `restore` in its frontmatter, with an entry in `BLOCKED.md`. It never stops other runnable tasks. The next task
is the first `queued` task, in epic and task order, whose `depends_on` tasks
are all committed. A `dropped` task was abandoned with
`sdlc set <task> status=dropped`: it is never scheduled or committed, counts
as done for its epic, and never blocks the cycle.

## Epic states

```
draft -> review -> clean -> closing -> done
                     any state -> blocked
```

`sdlc-spec` writes `draft`. `sdlc-spec-review` moves an epic to `review`
while it runs and to `clean` when it completes. `sdlc-close` moves it to
`closing` after follow-up triage and to `done` when the close run
completes. Every epic records `base_rev` when its first task starts.

`sdlc status` derives the phase from these states and the files above. Never
derive the phase yourself.
