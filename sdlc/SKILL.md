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
2. Read `$KIT/references/{loop,schema,roles,layout,gates,style}.md` once.
3. Read `.sdlc/HANDOFF.md` if it exists.
4. Act on the phase. Run `$SDLC status` again after every phase and every
   task. Never derive the phase yourself.

| Phase | Action |
| --- | --- |
| `brief` | Write the user's request into `.sdlc/BRIEF.md`, then set `mode` in `config.toml`. Use `research` to decide whether or how to make a big change. Use `review` for a review with no changes, which needs no brief. Use `audit` for a review followed by fixes. Use `rewrite` for a reimplementation in a new language or framework. Use `build` for everything else. Set `[docs] site` to `vitepress` when the user wants a documentation website. Ask only what you cannot infer. |
| `orient` | Invoke `sdlc-orient`. |
| `configure` | Fill `[commands]` from the Commands section of `orientation/INDEX.md`. With `[docs] site = "vitepress"`, add the `docs` and `docs_verify` keys from `$KIT/references/docs-site.md`. Show the commands to the user and ask once for confirmation. Skip the question when the user supplied them. |
| `review` | Invoke `sdlc-review`. |
| `explore`, `dossier`, `dossier-review`, `decide` | Invoke `sdlc-research`. Never choose the option yourself. |
| `spec` | Invoke `sdlc-spec`. When status lists problems, fix them in the spec files. |
| `spec-review` | Invoke `sdlc-spec-review` for the target epic. |
| `gates` | Invoke `sdlc-gates`. |
| `task` | Invoke `sdlc-task` for the target task. |
| `commit` | Invoke `sdlc-commit` for the target task. |
| `close` | Invoke `sdlc-close` for the target epic. |
| `pr` | Invoke `sdlc-pr` for the target. |
| `blocked` | Report `.sdlc/BLOCKED.md` to the user and stop. |
| `done` | Run `$SDLC tmp --clean`. Summarize the commits, open follow-ups, and decisions for the user. In review mode, summarize `.sdlc/review/INDEX.md` and change nothing. |

## 2. Continue after a phase ends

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
  and runs, and continues epic numbering. It also archives the orientation when the cycle committed
  code, so the map is rebuilt. Then start again from the brief.

## 3. Run autonomously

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

## 4. Spawn children

- Every child prompt carries the packet in `$KIT/references/roles.md`.
  Children start with zero context.
- Pass each agent the model the script assigned to it when the harness can
  choose a model per agent. See the model groups in
  `$KIT/references/roles.md`.
- Run at most `[harness] max_concurrent` children at once. Batch the rest.
  Never nest deeper than `[harness] max_depth`.
- A fresh agent for every builder, test author, critic, verifier, and
  arbiter. Never reuse a child's context across tasks or rounds.

## 5. Handoff

After every phase and every task, rewrite `.sdlc/HANDOFF.md` from
`$KIT/references/templates.md`. Status carries the state. The handoff
carries what status cannot know: the kit path, the last report paths, and
notes for the next session.

## 6. Write and talk like an engineer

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
  brief, orientation, review, handoff, decisions, blocked entries, change
  records, and PR drafts. Fix every problem it prints.

## 7. Non-negotiable rules

- Use the detected VCS. jj comes first. Never mix jj and git commands.
- Never push, publish, or create a pull request without an explicit request
  in the current session. A config value is not a request.
- One semantic commit per clean task, only after `$SDLC check-commit`
  passes.
- Accept only results that `$SDLC reconcile` marked COMPLETE.
- Never track or commit `.sdlc/`.
- Never write to `/tmp` or any system temp directory, and tell every child
  the same. Scratch work goes in a directory from `$SDLC tmp <name>`, under
  `.sdlc/tmp/`. Run `$SDLC tmp --clean` after every committed task and
  before reporting `done`.
- Do not over-engineer. If a step needs machinery that will never be used,
  stop and ask the user.
