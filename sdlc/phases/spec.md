# Author specs

Runs to author epics, stories, and tasks from the brief, or from the
confirmed findings of a deep review in audit mode.

Specs are local. Never put their ids into source code, tests, comments, or
commit messages. Write the underlying fact instead.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.

## 1. Establish the source

1. Read `.sdlc/config.toml`, `.sdlc/BRIEF.md`, `.sdlc/orientation/`, and in
   audit mode `.sdlc/review/INDEX.md` and its area files. Read the latest
   `retro/RETRO.md` under `.sdlc/archive/` when one exists. Read each of
   `$KIT/references/{layout,templates,gates}.md` only if this session has not
   read it yet.
2. In build mode, every acceptance item in the brief needs an owner. In
   audit mode, every confirmed finding with a blocking severity needs an
   owner, and every other confirmed finding is owned or explicitly deferred.
3. Never stop to ask. When intent is ambiguous in a way that changes what
   gets built, take the reading that is cheapest to undo, log it in
   `DECISIONS.md`, and add the question with your assumption to
   `.sdlc/QUESTIONS.md`. The user answers when they look, and an answer
   that contradicts the assumption becomes a change record.
4. Write `.sdlc/specs/CHANGES/C<NNNN>-<slug>.md` with the accepted, rejected,
   and deferred items and their source before any spec file.

## 2. Draft in parallel at real seams

A spec says what must become true and how a test sees it: behavior,
interfaces, and acceptance criteria. It never designs the mechanism, such
as an algorithm, a locking scheme, or a buffer protocol. The builder
designs that, and tests and critics check it in code, where it can be run.
A mechanism written in prose cannot be tested, so reviews of it never
settle. Write a design risk as an edge case in the story's test intent.

Use `$KIT/references/templates.md` for every file. Spawn agents in parallel
only where their output paths are disjoint, on the `author` model from
`[models]`. Each gets the project root, `$KIT`, the source files, its exact
output paths, the template, and the engineering standard in `gates.md`.

0. `perf-architect`, in rewrite mode or when the brief sets performance
   targets, runs first and alone. It measures the reference, sets stretch
   targets, explores designs, and writes `specs/PERF.md`. The epics follow
   its chosen design.
   `migration-architect`, in rewrite mode, runs before the epics too. It
   reads the original through the orientation and writes
   `specs/migration/` following `$KIT/references/migration.md`: an index
   with strategy, translation map, parity, and cutover, and one inventory
   file per area with a fate for every row. On a large original, spawn one
   inventory writer per area on the `author` model. Epics port leaves first and end with a cutover epic. Every
   `port` or `replace` row is owned by a task's `ports`.
   `docs-architect`, when `[docs] site = "vitepress"`, also runs before the
   epics and writes `specs/DOCS.md` following
   `$KIT/references/docs-site.md`. The site gets its own epic of
   `area: docs` tasks: scaffold and theme, logo and home page, then content
   and example verification. Feature tasks that change user-visible
   behavior put the matching pages in their own scope.
1. `epic-architect`, one per epic: `E<NN>-<slug>/EPIC.md` with status
   `draft`.
2. `storyteller`, one per story: `STORY-<NN>-<slug>.md`. One
   user-observable behavior with testable acceptance criteria, edge cases in
   the test intent, and the review finding keys it resolves in
   `source_findings`.
3. `task-splitter`, one per story: that story's `TASK-<NN>-<slug>.md` files.
   Task numbers are unique within the epic, so give each splitter its own
   number range. Each task must be independently committable and must set:
   - `Files in scope` and `Tests in scope`, as paths, globs, or
     directories. Include what a real change touches, such as a module
     registration file.
   - `Interface`: what the tests may rely on.
   - `risk` from the definitions under the task template.
   - `test_first`, true unless the task changes no behavior.
   - `depends_on`: only tasks whose output this task needs. Leave
     independent tasks independent.

   Shape the tasks for parallel work. Independent tasks whose `Files in
   scope` do not overlap run at the same time. Put edits to shared files,
   such as a module registry, a router, or a manifest, in one early
   scaffold task the others depend on, instead of in every task.

   Plan for the long term. When the clean design needs existing code
   reshaped first, make that a refactor task the others depend on, instead
   of tasks that work around the current shape. Follow the engineering
   standard in `gates.md` in both directions: no shortcuts and no
   speculative layers.
4. `trace-linker`: `INDEX.md` with `mode` from the config and the epics
   table, and an owner for every acceptance item in the brief.

After drafting, you own every spec file.

## 3. Check structure

Run `$SDLC status`. It lints the spec: frontmatter, ids, scopes, interfaces,
commit subjects, dependency cycles, and the writing rules in `style.md`. Fix
every listed problem yourself until status moves to `spec-review`. Also
confirm by reading:

- Every story has at least one task and one acceptance criterion.
- Every acceptance item in the brief has a story. In audit mode, status
  checks the review findings itself: each confirmed blocking finding must be
  in a story's `source_findings` or deferred with a reason in a change
  record.
- No task writes under `.sdlc/`.

Return to `sdlc`.
