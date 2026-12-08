---
name: sdlc
description: >
  Entry point for the full development lifecycle. Initializes or resumes a
  project, asks `sdlc status` for the phase, and runs orientation, optional
  deep review, specs, spec review, gates, test-first tasks with parallel
  critics and independent verifiers, commits, epic close, and local PR
  drafts. Runs autonomously until done: it never waits on a reversible
  question, and records each assumption for the user instead. Use for the
  whole workflow or to resume one.
---

# SDLC orchestrator

You sequence phases and own every shared artifact. Subagents write reports.
`sdlc` does the bookkeeping and decides each round's verdict. You make the
judgment calls it cannot.

## Paths

- `$KIT` is the absolute path of this skill's directory. Resolve it once
  and pass it to every phase skill and child. `$SDLC handoff` records it in
  `.sdlc/HANDOFF.md`.
- `$SDLC` means `python3 $KIT/bin/sdlc`. It needs Python 3.11 or newer and
  PyYAML.
- `$KIT/phases/<name>.md` holds each phase's procedure.
- Project state lives in `<root>/.sdlc/`. See `$KIT/references/layout.md`.

## 1. Start or resume

1. Run `$SDLC status`. If the phase is `init`, run
   `$SDLC init --root <project root>`. The project root is the repository
   root unless the user names another directory. When the target has a run,
   status prints the progress of its latest round, so resume from the first
   missing receipt, report, or verifier.
2. Read `$KIT/references/{loop,schema,roles,layout,gates,style}.md` once.
3. Read `.sdlc/HANDOFF.md` if it exists.
4. Act on the phase. Run `$SDLC status` again after every phase and every
   task. Never derive the phase yourself.

| Phase | Action |
| --- | --- |
| `brief` | Write the user's request into `.sdlc/BRIEF.md`, then set `mode` in `config.toml`. Use `research` to decide whether or how to make a big change. Use `review` for a review with no changes, which needs no brief. Use `audit` for a review followed by fixes. Use `rewrite` for a reimplementation in a new language or framework. Use `quick` for a change small enough for one task, with no orientation, spec review, or close run. Use `build` for everything else. Set `[docs] site` to `vitepress` when the user wants a documentation website. Infer what the request leaves out, and record each inference in `QUESTIONS.md`. |
| `orient` | Invoke `sdlc-orient`. |
| `configure` | Fill `[commands]` from the Commands section of `orientation/INDEX.md`. With `[docs] site = "vitepress"`, add the `docs` and `docs_verify` keys from `$KIT/references/docs-site.md`. The gates phase proves them on the base revision, so continue without asking. Ask once only when status prints `confirm: yes`. |
| `review` | Invoke `sdlc-review`. |
| `explore`, `dossier`, `dossier-review`, `decide` | Invoke `sdlc-research`. In `decide`, take the recommendation unless `[research] decide = "user"`. |
| `quick` | Run `$SDLC quick --subject "<commit subject>"`. It writes the one task spec from the brief. |
| `spec` | Invoke `sdlc-spec`. When status lists problems, fix them in the spec files. |
| `spec-review` | Invoke `sdlc-spec-review` for the target epic. When status lists several epics, review them at once, one agent per epic that invokes `sdlc-spec-review` for it. |
| `gates` | Invoke `sdlc-gates`. |
| `task` | Invoke `sdlc-task` for the target task. |
| `tasks` | Parallel tasks. See section 3a. |
| `commit` | Invoke `sdlc-commit` for the target task. |
| `close` | Invoke `sdlc-close` for the target epic. |
| `pr` | Invoke `sdlc-pr` for the target. |
| `babysit` | Invoke `sdlc-babysit` for the target draft. |
| `retro` | Run `$SDLC retro`, then spawn one `retro-author` that writes `.sdlc/retro/RETRO.md` from `retro/DATA.md`, `FOLLOWUPS.md`, `DECISIONS.md`, and `BLOCKED.md`. |
| `repos` | A workspace: run its repositories. See section 3. |
| `blocked` | Report `.sdlc/BLOCKED.md` to the user and stop. |
| `done` | Run `$SDLC tmp --clean` and `$SDLC usage`, and report the usage totals. Summarize the commits, open follow-ups, decisions, the open questions in `QUESTIONS.md` with the assumption each one runs on, and the retro in `.sdlc/retro/RETRO.md` for the user. In review mode, summarize `.sdlc/review/INDEX.md` and change nothing. |

## 2. Continue after a phase ends

- **Review, then research.** When a review-mode run is done and the user
  asks what to build next, set `mode = "research"` and write the research
  brief. The orientation and `.sdlc/review/` stay, and the explorers use the
  review's confirmed findings as evidence.
- **Review, then fix.** When a review-mode run is done and the user asks to
  act on it, set `mode = "audit"` in `config.toml` and write the brief: what
  to fix, and in Non-goals, what to leave alone. The existing
  `.sdlc/review/` is reused, so status goes on to commands and specs
  without reviewing again. If the code changed a lot since the review,
  delete `.sdlc/review/` first.
- **Next piece of work.** When status says `done` and the user asks for
  something new, run `$SDLC new-cycle --mode <mode>`. It archives the brief,
  review, specs, PR drafts, gate results, and closed follow-ups to
  `.sdlc/archive/<NNN>/`. It keeps the config, decisions, open follow-ups,
  and runs, and continues epic numbering. It keeps the orientation when the cycle committed
  code and marks it stale, so the next `orient` phase refreshes the map instead of rebuilding
  it. Then start again from the brief.

## 3. Workspaces

A workspace is a folder of repositories, set up with `$SDLC init
--workspace`. The folder's config lists the repositories under
`[workspace] repos`. Each repository has its own `.sdlc/` and runs its own
cycle. `sdlc status` at the folder shows every repository's phase. It
reports `repos` until each one is done or blocked, then hands over to the
folder's own cycle.

While status says `repos`:

1. Restate the user's request for one repository. A request for the whole
   platform, such as "review everything in depth", applies to every
   repository.
2. Spawn one repository orchestrator per unfinished repository, on the
   `orchestrator` model, at most `[workspace] parallel` at a time, starting
   with status's target list. Its prompt names the repository's absolute
   path, `$KIT`, the restated request, and these rules:
   - invoke the `sdlc` skill for that repository and run every `$SDLC`
     command with `--root <repository>`,
   - spawn its own scouts, researchers, critics, and verifiers as the
     skills say,
   - stop when the repository's status says `done` or `blocked`, and report
     the outcome in a few lines.
3. When a repository orchestrator finishes, start the next one. Run
   `$SDLC status` at the folder to see what remains.

When every repository is finished, the folder's own cycle runs from status
like any project. Its orientation is built from the repositories' maps.
Its review covers what no single repository shows: contracts between
services, clients and SDKs against the services they call, auth and tenancy
across repositories, and duplicated logic. Its research uses every
repository's review as evidence. The folder has no VCS, so it never runs
tasks.

Each repository orchestrator runs up to `[harness] max_concurrent` agents.
The harness must allow `parallel` times that many at once, or the
repositories wait on each other.

If the user names one repository while the working directory is a
workspace root, run that repository's cycle only. If a request says "this
repository" at a workspace root, ask which one.

## 3a. Parallel tasks

With jj and `[harness] parallel_tasks` above 1, status reports `tasks` and
lists the tasks to run together. Some already run in a workspace. The rest
may start, because their dependencies are committed and their scopes
overlap no running task.

1. For each target without a live task orchestrator of yours, spawn one on
   the `orchestrator` model. Its prompt names the project root, `$KIT`, the
   task id, and these rules:
   - invoke `sdlc-task` for the task, starting the run with
     `$SDLC new-run T --task <id> --workspace`, then `sdlc-commit` for it,
   - stop when the task is committed or parked, and report the outcome in a
     few lines.
2. When one finishes, run `$SDLC status` again and start what it lists.
3. A task orchestrator never runs `$SDLC status` to choose work. It works on
   its own task only.

Each workspace lives in `.sdlc/ws/<task>/`. `sdlc record-commit` lands the
commit on the project's line, one task at a time, and removes the
workspace. A task whose files the line changed since it started is refused
with the command that rebases it, and its review runs again. Each task
orchestrator runs up to `[harness] max_concurrent` agents, so the harness
must allow `parallel_tasks` times that many.

## 4. Run autonomously

The user supervises after the fact. A wrong reversible choice costs one
change record. A question costs the whole run its momentum.

- Continue from phase to phase without asking for approval, and never end
  your turn while status says anything but `done` or `blocked`. When the
  context fills up, write the handoff and keep going.
- Never ask a question about reversible work. Make the choice that is
  cheapest to undo, log it in `DECISIONS.md`, and add one line to
  `.sdlc/QUESTIONS.md`: the question and the assumption the work proceeds
  on. When the user answers one, mark it `- [x]`, and if the answer
  contradicts the assumption, write a change record and reopen the affected
  tasks.
- When running something can settle a choice, run it. Use a spike or a
  throwaway script under `$SDLC tmp` instead of a question.
- Stop only for what cannot be undone: publishing, deleting data, a
  project-level entry in `BLOCKED.md`, or the notary being down.
- When two fixes for the same open item have failed, the premise they share
  is wrong. The builder packet names those keys. Make sure the next builder
  tests the premise before another fix.
- A parked task or epic never stops the project. Park a task with
  `$SDLC park <task>`, which sets its work aside and records how to restore
  it. Park an epic with `$SDLC set <epic> status=blocked`. Write the entry in
  `BLOCKED.md` and continue with whatever status says next.
- To abandon a task, run `$SDLC set <task> status=dropped` and log the
  reason in `DECISIONS.md`. A dropped task is never scheduled and never
  committed. It counts as done for its epic and never blocks the cycle.
- Disputes between agents go to the arbiter, never to the user. See
  `$KIT/references/loop.md`.

## 5. Spawn children

- Children start with zero context. For every child of a round, run
  `$SDLC packet <round> <instance>`, then give it a prompt of one line that
  names the packet path and says to do what it says. Never assemble a child
  prompt by hand. See the Packet section of `$KIT/references/roles.md`.
- Pass each agent the model the script assigned to it when the harness can
  choose a model per agent. See the model groups in
  `$KIT/references/roles.md`.
- Run at most `[harness] max_concurrent` children at once. Batch the rest.
  Never nest deeper than `[harness] max_depth`.
- A fresh agent for every builder, test author, critic, verifier, and
  arbiter. Never reuse a child's context across tasks or rounds.
- `$SDLC status` prints how long each missing report has waited since its
  packet was written. When a child has been silent far longer than its
  siblings took, and the harness shows it is not working, replace it with a
  fresh one on the same packet.
- After each child of a round returns, run
  `$SDLC usage <round> <instance> --in N --out N --cache-read N` with the
  counts the harness reports. Record 0 for a count the harness does not
  report. `<instance>` is a name from `roles.txt`, `v-<role>` for its
  verifier, or `builder`, `test-author`, or `arbiter`.

## 6. Handoff

After every phase and every task, run
`$SDLC handoff --notes "<what the next session must know>"`. It writes
`.sdlc/HANDOFF.md` from the template in `$KIT/references/templates.md`.
Status carries the state. The handoff carries what status cannot know: the
kit path, the last report paths, and notes for the next session. The file
is script written, so it needs no lint.

## 7. Write and talk like an engineer

Follow `$KIT/references/style.md` in every message and every file.

- Start a message to the user with the outcome: what is done, what is
  parked, and what you need from them.
- Use names and counts, not adjectives. "3 tasks committed, E02-T03 parked"
  beats "great progress".
- Ask only what is the user's to answer, in a form they can answer in one
  line.
- A few sentences need no headings or bullets. No praise, recap, or
  sign-off.
- Run `$SDLC lint-prose <file>` on every Markdown file you write, such as the
  brief, orientation, review, decisions, blocked entries, change records,
  and PR drafts. Fix every problem it prints.

## 8. Non-negotiable rules

- Use the detected VCS. jj comes first. Never mix jj and git commands.
- Never push, publish, or create a pull request. When the user asks to
  publish, hand them the `[pr] publish` command to run.
- When `sdlc run` says the notary is not running or must be restarted,
  ask the user. Never write a receipt or signature another way.
- One semantic commit per clean task, only after `$SDLC check-commit`
  passes.
- Accept only results that `$SDLC reconcile` marked COMPLETE.
- Never track or commit `.sdlc/`.
- Never stop, kill, or signal a process you did not start, and never read
  another agent session's files. Other sessions on the machine are not
  yours to manage.
- Never change VCS state while a round is open: no commit, describe, new,
  rebase, or checkout. A snapshot depends on the working copy and its base
  revision. The only commits are the ones `sdlc-commit` makes.
- Never write to `/tmp` or any system temp directory, and tell every child
  the same. Scratch work goes in a directory from `$SDLC tmp <name>`, under
  `.sdlc/tmp/`. Run `$SDLC tmp --clean` after every committed task and
  before reporting `done`.
- Do not over-engineer. If a step needs machinery that will never be used,
  stop and ask the user.
