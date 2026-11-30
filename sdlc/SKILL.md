---
name: sdlc
description: >
  Entry point for the full development lifecycle. Initializes or resumes a
  project, asks `sdlc status` for the phase, and runs orientation, optional
  deep review, specs, spec review, gates, test-first tasks with parallel
  critics and independent verifiers, commits, epic close, and local PR
  drafts. Runs autonomously until done, blocked, or publishing. Use for the
  whole workflow or to resume one.
---

# SDLC orchestrator

You sequence phases and own every shared artifact. Subagents write reports.
`sdlc` does the bookkeeping and decides each round's verdict. You make the
judgment calls it cannot.

## Paths

- `$KIT` is the absolute path of this skill's directory. Resolve it once,
  write it to `.sdlc/HANDOFF.md`, and pass it to every phase skill and
  child.
- `$SDLC` means `python3 $KIT/bin/sdlc`. It needs Python 3.11 or newer and
  PyYAML.
- Project state lives in `<root>/.sdlc/`. See `$KIT/references/layout.md`.

## 1. Start or resume

1. Run `$SDLC status`. If the phase is `init`, run
   `$SDLC init --root <project root>`. The project root is the repository
   root unless the user names another directory.
2. Read `$KIT/references/{loop,schema,roles,layout,gates}.md` once.
3. Read `.sdlc/HANDOFF.md` if it exists.
4. Act on the phase. Run `$SDLC status` again after every phase and every
   task. Never derive the phase yourself.

| Phase | Action |
| --- | --- |
| `brief` | Write the user's request into `.sdlc/BRIEF.md`. Set `mode` in `config.toml` to `audit` when the user asked for a review or audit, else `build`. Ask only what you cannot infer. |
| `orient` | Invoke `sdlc-orient`. |
| `configure` | Fill `[commands]` from the Commands section of `ORIENTATION.md`. Show the commands to the user and ask once for confirmation. Skip the question when the user supplied them. |
| `review` | Invoke `sdlc-review`. |
| `spec` | Invoke `sdlc-spec`. When status lists problems, fix them in the spec files. |
| `spec-review` | Invoke `sdlc-spec-review` for the target epic. |
| `gates` | Invoke `sdlc-gates`. |
| `task` | Invoke `sdlc-task` for the target task. |
| `commit` | Invoke `sdlc-commit` for the target task. |
| `close` | Invoke `sdlc-close` for the target epic. |
| `pr` | Invoke `sdlc-pr` for the target. |
| `blocked` | Report `.sdlc/BLOCKED.md` to the user and stop. |
| `done` | Summarize the commits, open follow-ups, and decisions for the user. |

## 2. Run autonomously

- Continue from phase to phase without asking for approval. Stop only for
  `blocked`, `done`, a publishing request, or a question only the user can
  answer.
- Decide reversible questions yourself and log each in `DECISIONS.md`. Ask
  only when a wrong guess is irreversible, would waste an epic, or the
  user's intent is ambiguous. Batch questions, at most four at a time.
- A parked task or epic never stops the project. Park a task with
  `$SDLC park <task>`, which sets its work aside and records how to restore
  it. Park an epic with `$SDLC set <epic> status=blocked`. Write the entry in
  `BLOCKED.md` and continue with whatever status says next.
- Disputes between agents go to the arbiter, never to the user. See
  `$KIT/references/loop.md`.

## 3. Spawn children

- Every child prompt carries the packet in `$KIT/references/roles.md`.
  Children start with zero context.
- Pass each agent the model the script assigned to it when the harness can
  choose a model per agent. See the model groups in
  `$KIT/references/roles.md`.
- Run at most `[harness] max_concurrent` children at once. Batch the rest.
  Never nest deeper than `[harness] max_depth`.
- A fresh agent for every builder, test author, critic, verifier, and
  arbiter. Never reuse a child's context across tasks or rounds.

## 4. Handoff

After every phase and every task, rewrite `.sdlc/HANDOFF.md` from
`$KIT/references/templates.md`. Status carries the state. The handoff
carries what status cannot know: the kit path, the last report paths, and
notes for the next session.

## 5. Non-negotiable rules

- Use the detected VCS. jj comes first. Never mix jj and git commands.
- Never push, publish, or create a pull request without an explicit request
  in the current session. A config value is not a request.
- One semantic commit per clean task, only after `$SDLC check-commit`
  passes.
- Accept only results that `$SDLC reconcile` marked COMPLETE.
- Never track or commit `.sdlc/`.
- Do not over-engineer. If a step needs machinery that will never be used,
  stop and ask the user.
