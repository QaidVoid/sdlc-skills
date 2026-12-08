// User guide for the SDLC skill pack. Build with: typst compile docs/guide.typ

#let accent = rgb("#1f4e79")
#let muted = luma(105)
#let sans = "Noto Sans"

#set document(title: "SDLC skill pack: user guide")
#set page(
  paper: "a4",
  margin: (x: 2.2cm, top: 2.5cm, bottom: 2.2cm),
  header: context {
    if here().page() > 2 {
      set text(font: sans, size: 7.5pt, fill: muted)
      [SDLC skill pack #h(1fr) User guide]
      v(-0.5em)
      line(length: 100%, stroke: 0.4pt + luma(210))
    }
  },
  footer: context {
    if here().page() > 2 {
      set text(font: sans, size: 7.5pt, fill: muted)
      align(center, counter(page).display("1"))
    }
  },
)
#set text(font: "Libertinus Serif", size: 10.5pt, lang: "en")
#set par(justify: true, leading: 0.64em, spacing: 1.05em)
#set heading(numbering: "1.1")
#set list(indent: 0.5em, body-indent: 0.5em)
#set enum(indent: 0.5em, body-indent: 0.5em)

#show heading: set text(font: sans, fill: accent)
#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  v(0.3em)
  text(size: 19pt, it)
  v(0.5em)
}
#show heading.where(level: 2): it => { v(0.5em); text(size: 13pt, it); v(0.2em) }
#show heading.where(level: 3): it => { v(0.3em); text(size: 11pt, it) }

#show raw: set text(font: "JetBrains Mono", size: 8.7pt)
#show raw.where(block: false): box.with(
  fill: luma(241), inset: (x: 2.5pt, y: 0pt), outset: (y: 2.5pt), radius: 2pt,
)
#show raw.where(block: true): block.with(
  fill: luma(247), stroke: 0.5pt + luma(212), inset: 9pt, radius: 3pt, width: 100%,
)

#set table(
  inset: (x: 6pt, y: 5pt),
  stroke: (x, y) => if y == 0 { (bottom: 0.8pt + accent) } else { (bottom: 0.3pt + luma(212)) },
  fill: (x, y) => if y == 0 { accent.lighten(92%) },
)
#show table.cell.where(y: 0): set text(font: sans, size: 8.5pt, weight: "bold", fill: accent)
#show table: set text(size: 9.3pt)
#show table: set par(justify: false)

#let callout(label, color, body) = block(
  width: 100%, inset: (x: 10pt, y: 8pt), radius: 2pt, breakable: true,
  fill: color.lighten(93%), stroke: (left: 2.5pt + color),
)[#set par(justify: false)
#text(font: sans, size: 8pt, weight: "bold", fill: color, upper(label))#h(0.5em)#body]
#let tip(body) = callout("Tip", rgb("#2e7d32"), body)
#let warn(body) = callout("Watch out", rgb("#b71c1c"), body)
#let note(body) = callout("Note", accent, body)
#let say(body) = block(
  width: 100%, inset: (x: 10pt, y: 8pt), radius: 3pt, breakable: false,
  fill: rgb("#fff8e6"), stroke: 0.5pt + rgb("#e3c46d"),
)[#text(font: sans, size: 7.5pt, weight: "bold", fill: rgb("#8a6a00"))[YOU SAY]#linebreak()#emph(body)]

#let stage(name, out) = box(
  inset: (x: 6pt, y: 5pt), radius: 3pt, stroke: 0.7pt + accent, fill: accent.lighten(93%),
)[#text(font: sans, size: 8.5pt, weight: "bold", fill: accent, name)#linebreak()#text(font: sans, size: 7pt, fill: muted, out)]
#let next = box(baseline: -40%, text(fill: accent, size: 13pt, sym.arrow.r))

// Title page

#page(header: none, footer: none)[
  #v(4.5cm)
  #text(font: sans, size: 32pt, weight: "bold", fill: accent)[SDLC skill pack]
  #v(0.1cm)
  #text(font: sans, size: 14pt, fill: muted)[User guide for agentic development, from brief to commit]
  #v(0.8cm)
  #line(length: 35%, stroke: 2.5pt + accent)
  #v(0.8cm)
  #block(width: 82%)[
    #set text(size: 11pt)
    How to run the pack in every common situation: building a feature,
    starting from nothing, auditing a codebase, fixing a bug, resuming,
    unblocking, tuning for speed or rigor, and publishing pull requests.
    It ends with a command reference, a troubleshooting table, and a map of
    every file the pack writes.
  ]
  #v(1fr)
  #text(font: sans, size: 9pt, fill: muted)[#datetime.today().display("[day] [month repr:long] [year]")]
]

#page(header: none, footer: none)[
  #outline(title: text(font: sans, fill: accent)[Contents], depth: 2, indent: auto)
]
#counter(page).update(1)

= What the pack is

The pack is twelve skills for an AI coding agent plus one script. Together they
take a project from a written request to reviewed, committed code with as
little supervision as possible.

You talk to one skill, `sdlc`. It reads the project state, works out the
current phase, and hands each phase to its own skill. Each skill is a two
sentence stub that points at its procedure in `sdlc/phases/`, and
`sdlc status` prints that doc as the `doc:` line for the current phase.
Those skills spawn
fresh subagents for the actual work: scouts, researchers, test authors,
builders, critics, verifiers, and an arbiter. Everything that needs no
judgment, such as hashes, ids, paths, state changes, and the verdict of each
review round, is done by the script `sdlc/bin/sdlc`. Agents call it instead
of computing those things themselves, so they cannot get them wrong.

== Why it produces fewer bugs

- *Tests come first, from someone else.* A test author that never sees the
  implementation writes tests from the acceptance criteria. They must fail
  before any code is written, and they are frozen afterwards.
- *Reviews run on a frozen snapshot.* Critics read a hashed copy of exactly
  what the builder produced. Every finding quotes the exact line. The commit
  gate refuses anything that differs from that snapshot by one byte.
- *Every blocking finding is checked.* An independent verifier confirms or refutes
  each finding that can block, running any `proof` command it carries and
  comparing the output. Findings below `block_on` in a fix loop skip the
  verifier and become follow-ups marked `unverified`. An arbiter settles
  uncertain, repeated, or disputed findings with a final ruling.
- *Evidence is mechanical.* Commands run through `sdlc run`, which writes the
  log and a receipt with the exit code and log hash. A report cannot claim a
  pass the receipt does not show.
- *The whole epic is reviewed at the end.* Tasks that are each clean can
  still break each other, so a final review reads the epic's whole diff and
  checks every acceptance criterion.
- *No shortcuts.* A `design` critic rejects patches over a defect and
  limitations claimed without a real constraint. A `perf` critic holds
  every change to stretch performance targets. See @standards.

== Why it needs little supervision

- `sdlc status` always knows the next step, so the agent never stalls.
- Reversible choices are made and logged in `DECISIONS.md` instead of asked.
  A question about intent gets an assumption the work proceeds on, written
  to `QUESTIONS.md` for you to answer whenever you look.
- Disputes go to the arbiter, not to you.
- A blocked task is parked and work continues on everything that does not
  depend on it.
- Only critical and major findings block code, and only critical findings
  block specs and dossiers. A blocking finding must show the failure it
  causes. Minor issues and nits become follow-ups, triaged once per epic.
- Review loops converge: later rounds check the fix, not the whole subject
  again. See @converge.

The agent stops only for what cannot be undone: publishing, which you run
yourself, deleting data, and a notary that is not running.

= Installation

== Requirements

- An agent harness that loads skills from a directory and can spawn
  subagents. The pack was written for kage, but uses nothing specific to it.
- Python 3.11 or newer, with PyYAML.
- jj (preferred) or git in the project. Without a VCS, only orientation,
  review, and spec work can run.

== Install the skills

Copy all twelve skill directories into one skills directory. They must be
siblings, because every phase skill finds the shared files in the `sdlc`
directory next to it.

```sh
cp -r sdlc sdlc-orient sdlc-review sdlc-spec sdlc-spec-review \
      sdlc-gates sdlc-task sdlc-commit sdlc-close sdlc-pr sdlc-research \
      sdlc-babysit ~/.config/kage/skills/
python3 ~/.config/kage/skills/sdlc/bin/sdlc check-install ~/.config/kage/skills
```

`check-install` prints `PASS` when every skill is present, every name matches
its directory, every referenced file exists, and every role in the config
template is defined.

#tip[In this guide, `sdlc <command>` is short for
`python3 <skills>/sdlc/bin/sdlc <command>`. An alias saves typing when you
inspect state by hand:
`alias sdlc='python3 ~/.config/kage/skills/sdlc/bin/sdlc'`.]

== Verify the pack itself

From a checkout of the pack:

```sh
python3 -m unittest discover -s tests -v
```

The tests build throwaway jj and git repositories and drive the script end to
end, including every reconcile verdict and the commit gate.

= Core concepts

== Phases

The `sdlc` skill moves through these phases. `sdlc status` decides which one
is current from the files in `.sdlc/`.

#block(width: 100%, inset: (y: 4pt))[
  #set par(justify: false, leading: 1.4em)
  #stage("brief", "your request") #next
  #stage("orient", "orientation/") #next
  #stage("configure", "gate commands") #next
  #stage("review", "audit mode only") #next
  #stage("spec", "epics, stories, tasks") #next
  #stage("spec-review", "per epic") #next
  #stage("gates", "VERIFY.md") #next
  #stage("task", "tests, build, review") #next
  #stage("commit", "one per task") #next
  #stage("close", "per epic") #next
  #stage("pr", "local drafts") #next
  #stage("retro", "retro/DATA.md") #next
  #stage("babysit", "untriaged PR logs") #next
  #stage("done", "summary")
]

`task` and `commit` repeat for every task. `close` runs when all tasks of an
epic are committed. `pr` appears only when `[pr] cadence` asks for drafts.
`retro` runs once the cycle has a run and no `RETRO.md`, and `babysit` runs
when a published draft has an untriaged `[pr] status` log. In `quick` mode
the orientation is optional, `spec` and `spec-review` are replaced by one
`sdlc quick` command, and `close` is skipped. Two more phases can appear at
any time: `blocked`, when nothing runnable remains, and `init`, before the
project has a `.sdlc/` directory.

== Modes <modes>

`mode` in the config sets what a cycle produces. Pick it by the question you
are asking.

#table(
  columns: (auto, 1fr, auto),
  [Mode], [Use it to], [See],
  [`research`], [Decide whether and how to make a big change, before any work. Ends with your decision.], [@research],
  [`review`], [Find what is wrong. Ends with a report and changes nothing.], [@review-only],
  [`audit`], [Review, then fix what the review found.], [@review-then-fix],
  [`build`], [Add a feature or fix a bug from your request.], [@build],
  [`quick`], [Ship one small task with one spec command. No orientation, spec review, or close run.], [@quick],
  [`rewrite`], [Reimplement in a new language or framework, with parity against the original.], [@migrate],
)

One project can run several cycles in a row, such as research, then
rewrite phase 1, then rewrite phase 2. See @new-cycle.

== Runs and rounds

Every review in the pack is a *run* made of *rounds*. A round has a fixed
lifecycle:

+ The change happens first, in fix loops. A builder writes code, or the
  orchestrator edits spec files.
+ `sdlc snapshot` freezes the round. It records the base revision and
  hashes what changed, records the subject under review, copies every
  subject file into the round, picks the roles to spawn, and writes the
  diff. Unchanged files are checked against the base revision, so a
  snapshot of LLVM takes about a second and a few hundred bytes. From
  round 2 it also writes `delta.patch`, the change since the previous
  round's copies.
+ Gate commands run through `sdlc run` and leave receipts.
+ All roles run in parallel. The orchestrator writes each child's inputs
  with `sdlc packet <round> <instance>` and gives the child a prompt of one
  line that names the packet file. Each child writes one report.
+ A verifier checks every report with a finding that could block. In fix
  loops, a report whose findings all count below the blocking severities
  and that claims no fix needs no verifier: its findings become follow-ups
  marked `unverified`. Research loops verify critical and major findings.
+ `sdlc reconcile` validates everything, decides the verdict, and writes
  `RECONCILED.md` plus the short `OPEN.md` that children read.

`sdlc status` prints the round's progress as `run:`, `gates:`, `reports:`,
`verifiers:`, and `verdict:` lines, so a resumed session continues at the
first missing receipt, report, or verifier. After each child returns, the
orchestrator records its tokens with
`sdlc usage <round> <instance> --in N --out N --cache-read N`. `sdlc usage`
without arguments prints the cycle's totals per run kind and role.

There are seven kinds of run.

#table(
  columns: (auto, auto, auto, 1fr),
  [Kind], [Skill], [Loop], [Subject],
  [`O`], [sdlc-orient], [research], [the whole repository],
  [`R`], [sdlc-review], [research], [the repository, a path set, or changes since a revision],
  [`E`], [sdlc-research], [research], [the evidence for a decision, with URLs allowed],
  [`D`], [sdlc-research], [fix], [the decision dossier: options, roadmap, spikes],
  [`S`], [sdlc-spec-review], [fix], [one epic's spec files],
  [`T`], [sdlc-task], [fix], [the working-copy change of one task],
  [`X`], [sdlc-close], [fix], [everything an epic changed since it started],
)

A *research loop* settles what is true. It ends when every finding is
confirmed, refuted, or turned into an open question. A *fix loop* changes
the subject until no confirmed finding at a blocking severity remains, or
its rounds run out.

== How loops converge <converge>

A reviewer can always find one more thing to say. If every round asked a
fresh panel to review the whole subject, the count of blocking findings
would never reach zero, and in early versions of this pack it did not. One
dossier review ran 21 rounds with a dozen new blocking findings in each.
Each fix loop now asks less of every round than of the one before.

- *The bar.* Every child's packet carries `references/bar.md`. The packet
  is the whole bar. A finding blocks only for a problem it can show, and
  CLEAN is the expected result of a good change.
- *Show the failure.* A blocking finding carries a `scenario`, the input
  and the wrong result it produces, or a `proof` command. Without one it
  counts as minor. A verifier can lower a severity the scenario does not
  earn.
- *Review the fix, not the subject.* After critics have reported once, a
  round spawns only the instances with open items plus one reviewer of the
  delta. They re-check their items and read `delta.patch`. A new finding
  outside the delta counts as minor, unless it is critical and proven.
- *Documents are not code.* Spec and dossier reviews block on critical
  findings only, for two rounds by default. A spec states behavior,
  interfaces, and acceptance criteria. A design risk becomes an edge case
  in a story's test intent, so code and tests settle it.
- *Rounds end.* When the last round still has open items, the critical
  ones park the work and the rest become follow-ups.
- *Rethink after two misses.* When an item stays open for two rounds, the
  next builder's packet names it and asks the builder to test the premise
  behind the failed fixes first.

Each snapshot freezes the rules version with `block_on` and `rounds_max`,
so a kit upgrade never changes the verdict of an open round.

== Verdicts

`sdlc reconcile` is the only judge of a round. The orchestrator acts on its
verdict and never overrides it.

#table(
  columns: (auto, 1fr),
  [Verdict], [What happens next],
  [`COMPLETE`], [The phase writes its output and moves on.],
  [`REWORK`], [A new round starts. A fresh builder, or the orchestrator for specs, fixes every open item.],
  [`RERUN`], [A report or receipt is missing or invalid. That role runs again with the validator's errors.],
  [`ARBITRATE`], [The arbiter rules on uncertain, repeated, or disputed findings, then reconcile runs again.],
  [`NEEDS_USER`], [A child reported BLOCKED because only you can supply something. The task or epic is parked and work continues elsewhere. An arbiter's question about intent no longer stops the round. It carries an assumption and goes to `QUESTIONS.md`.],
  [`BLOCKED`], [The rounds ran out with a critical item or a failing gate still open. The subject is parked like `NEEDS_USER`. Other leftovers become follow-ups and the round completes.],
)

== Severities

#table(
  columns: (auto, 1fr, auto),
  [Severity], [Meaning], [Blocks by default],
  [`critical`], [Wrong results, data loss, a security hole, a crash on a normal path.], [yes],
  [`major`], [Wrong behavior on a realistic edge case, a missing required test, a broken contract.], [yes],
  [`minor`], [A real but low-impact defect, or a maintainability problem with a concrete cost.], [no],
  [`nit`], [Style or wording. Never verified. Goes to follow-ups.], [no],
  [`info`], [Orientation scouts only. A verified structural fact.], [no],
)

`[review] block_on` decides which severities block task and close runs, and
`doc_block_on`, critical by default, decides it for spec and dossier
reviews. A blocking finding without a `scenario` or `proof` counts as
minor.

== Roles

#table(
  columns: (auto, 1fr),
  [Group], [Roles and job],
  [Scouts], [`cartographer`, `pipewright`, `toolsmith`, `warden` map layout, data flow, commands, and risk surfaces.],
  [Researchers], [`atlas`, `bugcatcher`, `sentinel`, `racewatch`, `errorkeeper`, `apiguard`, `testprobe`, `perfwatch`, `supply` cover nine review dimensions.],
  [Spec authors], [`epic-architect`, `storyteller`, `task-splitter`, `trace-linker` draft the spec at independent seams. `migration-architect` writes the migration plan, `perf-architect` the performance plan, and `docs-architect` the documentation plan when needed.],
  [Spec critics], [`spec-logic`, `spec-coverage`, `spec-testability`, `spec-consistency`.],
  [Task roles], [`test-author` writes failing tests. `builder` makes them pass. Critics `correctness`, `security`, `tests`, `standards`, `design`, `perf`, `integration`, `adversary`, and `supply` review. Rewrites add `parity`. Documentation tasks use `docs` and `visual`.],
  [Research], [Explorers `surveyor`, `prior-art`, `demand`, `valuer`, `skeptic` gather evidence. `prototyper` runs spikes. `decision-architect` writes the options and roadmap.],
  [Shared], [`v-<role>` verifiers check findings. The `arbiter` gives final rulings. The `retro-author` writes `retro/RETRO.md` from the numbers `sdlc retro` collects.],
)

The full catalog, including each role's contract, is in
`sdlc/references/roles.md`.

== Where state lives

All state is in `<project>/.sdlc/`. Its own `.gitignore` contains `*`, so
neither jj nor git ever tracks it, and no file of your project is touched to
ignore it. @files lists every file.

Scratch files stay in the project too. Agents get scratch directories from
`sdlc tmp`, commands run with `TMPDIR` pointed at `.sdlc/tmp/`, and the
checkout `sdlc gates` makes for a dirty working copy lives there. Nothing
fills `/tmp`, and `sdlc tmp --clean` empties the space after every commit.

= Configuration

`sdlc init` copies the template to `.sdlc/config.toml`. Most projects only
need `[commands]` filled in, and the first run proposes those for you.

== Commands

```toml
[commands]
build = "cargo build --all-targets"
test = "cargo test --all-targets"
verify = ["cargo fmt --check", "cargo clippy --all-targets -- -D warnings"]
test_focused = "cargo test --all-targets -- {filter}"
mutate = "cargo mutants --in-diff {diff}"
e2e = ""
bench = "cargo bench --bench parse -- --noplot"
size = "du -b target/release/app"
```

Every key is a *gate key* except five *tool keys*. Gate keys run on the
baseline and on every task. You can add your own, such as `lint`.

- `test_focused` runs only the named tests. `{filter}` is replaced with the
  test author's filter, shell-quoted. It powers the red check before
  implementation and the flaky check after it. Set it whenever your test
  runner can filter.
- `mutate` runs mutation testing and gives the `tests` critic hard evidence.
  `{diff}` is replaced with the round's `diff.patch`. It never fails a round
  by itself.
- `e2e` is a gate when an epic closes.
- `bench` and `size` are measurements. `sdlc gates` records them on the
  baseline, and every task records them again for the `perf` critic. They
  never block by themselves.

#table(
  columns: (auto, 1fr),
  [Runner], [`test_focused` value],
  [cargo], [`cargo test --all-targets -- {filter}`],
  [pytest], [`pytest -q -k {filter}`],
  [go], [`go test ./... -run {filter}`],
  [bun], [`bun test --test-name-pattern {filter}`],
  [vitest], [`npx vitest run -t {filter}`],
  [jest], [`npx jest -t {filter}`],
)

== Review settings

```toml
[review]
rounds_max = 3
block_on = ["critical", "major"]
doc_rounds_max = 2
doc_block_on = ["critical"]
close_critics = ["integration", "correctness", "adversary"]
docs_critics = ["docs", "visual", "standards"]

[review.task_critics]
low = ["correctness", "tests"]
medium = ["correctness", "tests", "design", "integration"]
high = ["correctness", "security", "tests", "design", "integration", "adversary"]
```

`perf` joins task and close critics whenever `bench` or `size` is set or
`specs/PERF.md` exists, because without a measurement it has nothing to
show. The first role of a tier also reviews the delta in each rework
round.

The task splitter gives every task a risk. `low` is a local, easily
reverted change. `medium` adds behavior or changes a contract. `high`
touches security, data integrity, concurrency, migrations, money, or a
public API. `supply` joins automatically whenever a manifest or lockfile
changes.

== Models

Each group in `[models]` takes one model id or a list. Empty means the
harness default.

```toml
[models]
critic = ["model-a", "model-b", "model-c"]
adversary = ["model-a", "model-b", "model-c"]
verifier = ["model-c", "model-a"]
arbiter = "model-a"
builder = ["model-b", "model-a"]
test_author = "model-c"
```

#table(
  columns: (auto, auto, 1fr),
  [Group], [A list means], [Effect],
  [`critic`, `adversary`], [ensemble], [Every role runs once per model. Three models give three independent `correctness` reports, and so on for every critic, scout, and researcher.],
  [`verifier`], [pool], [Each report is verified by the first listed model that differs from the model that wrote it.],
  [`builder`, `test_author`, `arbiter`], [rotation], [Round 1 uses the first model, round 2 the second, and so on. A rework round that is stuck gets a fresh model.],
  [`author`, `prototyper`, `orchestrator`], [one model], [`author` writes specs, plans, and the research dossier. `prototyper` builds spikes. `orchestrator` runs each repository in a workspace. Each does one job, so the critics that review the work supply the multi-model check.],
)

With the example above, a low-risk task round runs nine critic reports:
three roles times three models. The `model-a` and `model-b` reports are
verified by `model-c`, and the `model-c` reports by `model-a`. You never
assign models by hand. `sdlc snapshot` prints every instance with its model
and verifier model:

```
roles: correctness@model-a correctness@model-b correctness@model-c ...
  correctness@model-a  model=model-a  verifier=model-c
  correctness@model-b  model=model-b  verifier=model-c
  correctness@model-c  model=model-c  verifier=model-a
arbiter: model-a
```

Each report is written to `<instance>.md` and carries its `model`, and the
validator checks both. When several models flag the same line, the Open
table in `RECONCILED.md` lists the matching keys in its `also` column, so
the builder fixes the defect once. A defect several models found on their
own is a strong signal.

#warn[An ensemble multiplies critic and verifier cost by the number of
models, in every review phase: orientation, deep review, spec review, tasks,
and epic close. A single id in each list returns to one agent per role.]

#note[This only takes effect if your harness can choose a model per spawned
agent. If it cannot, every role runs on the session model. `sdlc status`
warns when a critic model has no different verifier model.]

== Other sections

#table(
  columns: (auto, 1fr),
  [Section], [What it controls],
  [`mode`], [`research` explores a big decision and ends with your choice. `review` maps the repository, writes a deep review, and stops. `build` goes from the brief to specs. `audit` adds a deep review first and builds specs from its findings. `rewrite` is a migration to a new language or framework. It adds the migration and performance plans, parity tests, and the `parity` and `perf` critics. `quick` writes a one task spec with `sdlc quick` and skips the orientation, the spec review, and the close run.],
  [`[docs]`], [`site`: `none` or `vitepress`. With `vitepress`, the spec plans a documentation site. See @docs-site.],
  [`[run]`], [`timeout_s` per command, `flaky_runs`, how often new tests rerun after implementation, `env_pass`, extra environment variables commands may see, and `confirm_commands`, which makes the configure phase ask you once to confirm `[commands]`. It is off by default, because the gates phase proves the commands on the base revision.],
  [`[harness]`], [`max_concurrent` agents at once, `max_depth` of nesting, and `parallel_tasks`, how many tasks run at once in jj workspaces. See @parallel.],
  [`[research]`], [`decide`: `agent`, the default, takes the dossier's recommendation and records it for you to overrule. `user` waits for your choice.],
  [`[workspace]`], [Only in a folder of repositories. `repos` lists them, largest first. `parallel` sets how many run at once. See @workspace.],
  [`[pr]`], [`cadence`: `none`, `per_task`, or `per_epic`. `publish`: the command the agent hands you to run. Agents never run it. `status` and `comments`: commands with `{url}` that fetch the pull request's state for `sdlc pr-status`.],
  [`[dependencies]`], [`deny` list, `allow` hints, and `add_prefixes`, the package-manager commands a builder may use.],
)

Only `[commands]`, `[dependencies]`, and `[run] env_pass` feed the config
hash. Changing them invalidates in-flight reports and reruns the gates.
Tuning anything else does not. Each snapshot freezes `block_on`,
`rounds_max`, and the rules version, so a change reaches the next round,
never an open one.

Commands see `PATH`, `HOME`, the locale, and common toolchain variables
such as `CARGO_HOME` and `GOPATH`, plus whatever `env_pass` names. A build
that needs another variable fails with a clear log. Add its name:

```toml
[run]
env_pass = ["DATABASE_URL", "NPM_*"]
```

Values of passed variables whose names look secret, such as `NPM_TOKEN`,
are masked in logs.

== Recipes

#table(
  columns: (auto, 1fr),
  [Goal], [Change],
  [Faster and cheaper], [`rounds_max = 2`. Put `medium` tasks on the `low` critic list. Narrow `researchers` in audit mode. Leave `mutate` empty.],
  [Maximum rigor], [A critic ensemble of two or three models, with verifiers on a model outside it. `block_on` adds `"minor"`. `flaky_runs = 5`. Set `mutate`. Add `"security"` to `close_critics`.],
  [Security-sensitive code], [Add `"security"` to the `low` and `medium` tiers, and to `close_critics`.],
  [Legacy code with lint debt], [Nothing. Gates mark pre-existing failures advisory. See @lint-debt.],
)

= Engineering and writing standards <standards>

Agents tend to take the cheap way out. They patch over a defect, call a
solvable problem a limitation, stop at the first speed that works, and pad
their writing. The pack pushes back on all four, in its rules and in its
checks. The rules live in `references/gates.md` and `references/style.md`.

== No shortcuts

- *Fix the cause.* A special case, retry, catch-all, or flag that hides a
  defect is a patch. The `design` critic reports it as `major`.
- *Earn every limitation.* The builder lists each limitation with the real
  constraint behind it: an external API, a platform rule, a non-goal, or a
  measured cost. "Out of scope" or "complex" does not count.
- *Plan for the long term.* When the clean fix needs existing code
  reshaped, the reshaping becomes its own task, and the work depends on it.
  No workaround ships "for now".
- *And no further.* Speculative abstraction, knobs, and generic layers for a
  single caller are findings too. Two real callers justify an abstraction.

The builder writes its plan in `approach` before review. The validator
rejects a builder report without one, and any limitation without its
constraint.

== Performance ambition

The current speed is a number to beat, never a ceiling.

- Every brief states performance targets, or says they do not matter.
- In `rewrite` mode, a `perf-architect` measures the original, sets stretch
  targets such as 10x or 100x, explores designs, and writes `specs/PERF.md`
  before any epic is drafted. `sdlc status` holds the spec phase until the
  plan is complete.
- A target may be missed only with a floor proof: a profile, plus a lower
  bound for the work, such as bytes over memory bandwidth. Without it, the
  `perf` critic reports a `major` finding.
- A measured 2x opportunity on a hot path, at no cost to clarity, is also
  `major`. Speed never excuses unclear code.

== Writing style

Every report, spec, decision, handoff, PR draft, and commit subject follows
`references/style.md`: lead with the point, name the file, line, or number,
say it once, no filler, no em dashes or semicolons. The validator enforces
the banned phrases and word limits on every report field.
`sdlc lint-prose <file>` checks any Markdown file. Edit the banned list in
`style.md` to tune it.

= Research before a big change <research>

Some changes are too big to start on instinct: rewriting the Linux kernel or
LLVM in Rust, replacing a core library, or splitting a monolith. They fail
in two ways. They deliver no value worth the cost, or they are too large to
finish. Research mode answers both questions with evidence before any code
changes. The agent takes the recommendation unless you set
`[research] decide = "user"`.

#say[Use the sdlc skill in research mode. Should we rewrite this codebase in
Rust? Compare a full rewrite, replacing one subsystem at a time, and doing
nothing.]

== What happens

+ *Frame.* The brief states the decision, what would justify a change, and
  what a good answer must contain.
+ *Map.* Orientation maps the project. On a very large tree, it maps the
  top level and the area the decision touches.
+ *Explore.* Five explorers gather evidence with verified citations:
  - `surveyor` measures size and shape with commands, such as lines per
    language and module, the dependency graph, test coverage, and churn,
  - `prior-art` finds earlier attempts, comparable projects, and upstream
    plans, and may cite a URL,
  - `demand` mines the issue tracker and discussions for what users ask
    for and how often, and compares features with similar projects,
  - `valuer` states what each option would buy, tied to evidence,
  - `skeptic` states why each option would fail.

  The results go to `.sdlc/research/evidence/`, split by area like a review.
+ *Spike.* For each option that could be recommended, a `prototyper` ports
  one representative module in a disposable checkout from `sdlc spike`. It
  measures the effort, the speed against the original, and how many
  existing tests pass. Estimates then rest on a measured rate, not a guess.
+ *Dossier.* Three `decision-architect` agents each draft `OPTIONS.md`
  and `ROADMAP.md`. A `decision-judge` scores them on a rubric written
  beforehand, picks a base, and grafts the strongest parts of the others
  into it.
+ *Attack.* The `skeptic`, `valuer`, and `adversary` critics review the
  dossier as a fix loop. Only critical findings block, for two rounds.
+ *Decide.* The agent takes the recommendation, records it in
  `DECISION.md` and in `QUESTIONS.md` so you can overrule it, and goes on.
  With `decide = "user"`, it shows you the options and waits for your
  choice instead.

== The dossier

`OPTIONS.md` always includes *doing nothing* as the baseline, so every
option must beat the status quo. The usual candidates are a full rewrite,
replacing one module at a time behind stable boundaries, rewriting only the
riskiest or hottest parts, and improving the code in place. Every option
states six things, and `sdlc status` checks that each one is there:

#table(
  columns: (auto, 1fr),
  [Field], [What it says],
  [Value], [What the option buys, tied to findings, never asserted.],
  [Cost], [A range with its basis: the measured size times the spike's rate.],
  [Risk], [What could sink it, and the mitigation.],
  [Reversibility], [How far in it can still be undone.],
  [First value], [When the first useful result lands.],
  [Evidence], [The finding keys and spikes behind the claims.],
)

`ROADMAP.md` splits the recommended option into phases. Each phase
*delivers* value on its own, so stopping after any phase still leaves the
project better off. Each phase has *exit criteria* that show it worked and
*kill criteria* that show the plan should stop or change. This is what
keeps an ambitious plan from becoming an unfinished one.

== Find what to build next

Research mode also answers "what should this project add next?". Every
candidate feature or improvement becomes an option, doing nothing stays the
baseline, and the recommendation ranks a shortlist. Each roadmap phase says
which options it ships. You pick one or several, and `DECISION.md` records
the list.

#say[Use the sdlc skill in research mode. Which features or improvements
should this project add next? Find candidates in the open issues and
discussions, in what comparable tools offer, and in weak spots in the code.
Rank the ones worth doing and group them into phases that each ship
something users notice.]

== After the decision

When the request covers the work too, the agent runs `sdlc new-cycle` with
the mode for phase 1, usually `rewrite` or `build`, and writes its brief
from the roadmap. The research stays in `.sdlc/research/` across cycles.
After each later cycle, the agent checks the roadmap's exit and kill
criteria, records the result, and starts the next phase unless a kill
criterion fired. Choosing to do nothing is a valid result: the dossier
records why.

= Workflows

Each workflow starts with what you say to the agent. Use the skill name, or
your harness's slash command for it. After that the agent runs on its own
until it finishes, parks everything, or needs you.

== Build a feature in an existing repository <build>

This is the default case.

#say[Use the sdlc skill. Add rate limiting to the public API: 100 requests
per minute per key, configurable, with a 429 and a Retry-After header when
exceeded.]

What happens:

+ `sdlc init` creates `.sdlc/`, and the agent writes your request into
  `BRIEF.md` with acceptance criteria it can test.
+ Four scouts map the repository. Their claims are verified, and the agent
  writes `.sdlc/orientation/`: an index, the main journeys, the risks, and
  one file per major module.
+ The agent proposes `[commands]` from what `toolsmith` found and *asks you
  once* to confirm them.
+ Specs are drafted, then reviewed per epic until no blocking finding
  remains.
+ `sdlc gates` records the baseline.
+ For each task: tests are written and shown to fail, the builder makes
  them pass, critics review, and a commit is made once the round is
  `COMPLETE`.
+ When an epic's tasks are committed, follow-ups are triaged and the whole
  epic is reviewed.
+ The agent summarizes the commits, decisions, and open follow-ups.

#tip[Write acceptance criteria as observable outcomes, such as "a 101st
request within a minute returns 429". They become the test author's input,
so vague criteria produce weak tests.]

== Start a new project from nothing

Orientation needs something to map, and the gates need a build that passes.
Give the agent a minimal skeleton first.

+ Create the repository and a skeleton that builds and has one passing
  test: `cargo init`, `bun init`, `uv init`, or similar.
+ Commit it: `jj commit -m "chore: initial skeleton"`.
+ Then ask for the project as in @build.

#say[Use the sdlc skill. Build a CLI that converts Markdown to HTML with
front matter support. Rust, no runtime dependencies beyond pulldown-cmark.]

#warn[Without a passing build on the baseline, `sdlc gates` blocks the
project, and `status` reports `blocked` until it passes.]

== Review only, change nothing <review-only>

#say[Use sdlc-review on this project. Full review only.]

Invoking the review skill directly means a review and nothing else. On a
project without `.sdlc/`, the agent runs `sdlc init --mode review`. Review
mode skips the brief and the gate commands. It maps the repository, runs
the nine researchers, gives a verifier to every report with a non-nit
finding, and writes the review.
Then `sdlc status` reports `done`, so the agent stops. No spec is written,
no code changes, and nothing is committed.

The review is a directory, `.sdlc/review/`, written by `sdlc review-report`
from the reconciled results, so no finding is lost in a summary:

#table(
  columns: (auto, 1fr),
  [File], [Contents],
  [`INDEX.md`], [A summary the agent writes, findings per area and severity, every critical and major finding with a link, and coverage by role and model.],
  [`security.md`, `correctness.md`, ...], [One file per area. Each confirmed finding in full: location, quoted line, impact, fix, the verifier's reason or the arbiter's ruling, and which other models found it. Nits at the end.],
  [`refuted.md`], [Findings a verifier or the arbiter rejected, with the reason.],
  [`questions.md`], [Questions only you can answer.],
)

A target too big for one pass, such as a folder of many repositories, is
reviewed as one run per module or repository. `sdlc review-report` then
merges every run into the one `.sdlc/review/`, and each finding key carries
its run, such as `R0002-identity/sentinel#F001`.

Through the orchestrator, say "use the sdlc skill in review mode" for the
same result.

== Fix what a review found <review-then-fix>

Read the review first, then ask for fixes:

#say[Use the sdlc skill in audit mode. Fix the critical and major findings
from the review. Leave the CLI flags alone.]

The agent switches `mode` from `review` to `audit` and writes the brief.
Anything you exclude goes in its Non-goals and is deferred with a reason.
It confirms the gate commands with you once. The existing review is
reused, so the spec phase starts at once from the confirmed findings.
If the code changed a lot since the review, delete `.sdlc/review/` first,
and audit mode reviews again.

== Audit an existing codebase

#say[Use the sdlc skill in audit mode. I want a full review of this service,
then fix everything critical and major.]

With `mode = "audit"`, a deep review runs after orientation. Nine
researchers read the code in parallel, and verifiers check every report
with a non-nit finding. The
result is `.sdlc/review/`, as in @review-only. The spec phase then turns every confirmed
blocking finding into a story, and every other confirmed finding is owned
or explicitly deferred in a change record.

If you only want the report, use review mode instead. See @review-only.

== Review a branch, a diff, or a few paths

Invoke the review skill directly. It stops after the report, as in
@review-only.

#say[Use sdlc-review on the changes since main.]

#say[Use sdlc-review on src/auth and src/session only, focusing on security.]

The agent starts an `R` run with `--since` or `--subject`. Researchers read
only that target, but keep their full dimensions. A target too large for
one agent is split into one run per top-level module.

#note[`sdlc-review` reads the orientation's module map. Run
orientation first on an unfamiliar repository. It is cached and reused.]

== Fix a bug

Describe the bug as behavior, with a reproduction.

#say[Use the sdlc skill. Exporting a report with an empty date range
crashes with an index error. Steps: open Reports, clear both dates, press
Export. Expected: an empty CSV with headers.]

The bug becomes a `test_first` task. The test author writes a test that
reproduces the crash, and the red run proves it fails before the fix. The
builder fixes it, and that test becomes the regression test.

== Do one small task in quick mode <quick>

A change that fits one task needs no map, no spec review, and no close run.

```sh
sdlc init --mode quick
sdlc quick --subject "fix: validate the export date range" \
      --file 'src/export/**' --risk low
```

The agent writes your request into `BRIEF.md`, then `sdlc quick` turns the
brief into a spec with one epic, one story, and one task, and prints
`task: E01-T01`. `--file` names the globs in scope and `--risk` picks the
critic tier. The task then runs through failing tests, build, review, and
commit as in @build, and the cycle is done once the task is committed.
When the brief outgrows one task, run `sdlc new-cycle --mode build` and
work normally.

== Start the next piece of work <new-cycle>

When status says `done` and you want something new in the same project,
such as a feature after an audit:

#say[Use the sdlc skill. Next, add mirror failover to the downloader.]

The agent runs `sdlc new-cycle --mode build`. That moves the finished
cycle's brief, review, specs, PR drafts, and gate results to
`.sdlc/archive/<NNN>/`. The config, decisions, follow-ups, and run history
stay. Epic numbering continues, so ids never repeat, and `sdlc status`
shows the cycle and the first free epic. When the archived cycle committed
code, the orientation stays in place and `orientation/stale.json` marks it
stale for the base revision. The next `orient` phase then runs an
incremental pass: scouts read the existing map and the changed files, and
the orchestrator replaces only the module files the changes made wrong or
missing. A review-only cycle writes no marker.

Closed follow-ups move to the archive too, so `FOLLOWUPS.md` only holds open ones.

`new-cycle` refuses while a task is in progress, and asks for `--force`
before it archives queued or parked tasks.

== Resume after an interruption

Sessions end, context fills up, machines restart. Nothing is lost.

#say[Use the sdlc skill and continue.]

The agent reads `HANDOFF.md`, asks `sdlc status` for the phase, and resumes
the active task from its latest round. Reports already written and
validated are kept. The orchestrator runs `sdlc handoff --notes` after
every phase and every task, so `HANDOFF.md` always holds the phase, the
latest round and reports, and the notes it recorded. The file is script
written, so it is never stale by an omitted edit.

== Unblock parked work

When a task cannot proceed, the agent parks it with `sdlc park`. That
command moves the task's changes out of the working copy, so other tasks can
start, marks the task `blocked`, and records a `restore` command in its
frontmatter. The reason and the exact question go into `.sdlc/BLOCKED.md`.

To unblock:

+ Read `.sdlc/BLOCKED.md`. Each entry names the task, the reason, the
  question, and the restore command.
+ Answer the question. Edit the brief or the spec, or just tell the agent.
+ Ask the agent to resume that task.

#say[E01-T04 is unblocked: tokens expire after 15 minutes, not 60. Resume
it.]

The agent restores the parked work, reopens the task with
`sdlc new-round --reopen`, and continues with a fresh builder.

A task the project no longer needs is dropped instead of parked: the agent
runs `sdlc set <task> status=dropped` and logs the reason in
`DECISIONS.md`. A dropped task never runs, never commits, and never blocks
the cycle or its epic.

A `## project` entry in `BLOCKED.md` means nothing at all can run, for
example a failing build on the baseline. Fix the cause, delete the entry,
and ask the agent to continue.

== Change the gate commands mid-project

Edit `[commands]` in `.sdlc/config.toml`. The config hash changes, so
`status` returns to the gates phase. `sdlc gates` reruns on the base
revision, in a temporary workspace if the working copy has changes. The
active task's reports now carry a stale hash, so the agent reopens the task
with a new round and reviews it again.

== Add a dependency

Builders may add dependencies only through the package manager, recorded
with a receipt:

```sh
sdlc run .sdlc/runs/T0004-e01-t03/round-01/deps --dep "cargo add serde --features derive"
```

The command must start with a prefix from `[dependencies] add_prefixes` and
may not chain shell operators. The `supply` critic then checks necessity,
maintenance, and cost. The commit gate refuses a manifest or lockfile change
without a receipt. With a receipt, every manifest and lockfile path is in
scope, so `Cargo.lock` may change alongside `Cargo.toml`.

== Draft and publish pull requests

Set the cadence:

```toml
[pr]
cadence = "per_epic"
publish = "git push -u origin HEAD && gh pr create --fill"
```

With `per_task` or `per_epic`, the agent writes local drafts to `.sdlc/pr/`.
They contain the title, what changed and why, the commits, the test plan with
receipt exit codes, and remaining risk. Nothing is pushed.

#say[Publish the PR draft for E01.]

The agent never runs the publishing command. It prints `[pr] publish` for
you to run, for example with `!` in the harness, and records the PR URL you
report back.

#tip[With jj, push with `jj git push --change @-`, which creates a
bookmark, then open the pull request for that bookmark. A small wrapper
script you trust is the cleanest `publish` value.]

== Watch a published pull request <pr-status>

Give the draft the commands that fetch its state from the forge:

```toml
[pr]
status = "gh pr view {url} --json state,mergeable,reviews"
comments = "gh pr view {url} --json comments"
```

After the pull request is published and its URL is recorded, the agent runs
`sdlc pr-status <draft>`, or with `--comments`, whenever it needs the
state. The command runs from the project root with `{url}` replaced by the
shell quoted URL, and its output lands in the next numbered log under
`.sdlc/pr/<draft>/`. When a log is newer than the draft's `triaged` key,
`sdlc status` reports the `babysit` phase. `sdlc-babysit` reads the new
logs, writes one fix task per real defect into the pull request's epic,
drafts replies the brief does not cover into
`.sdlc/pr/<draft>/REPLIES.md` for you to post, and marks the draft triaged
with `sdlc set`. Agents never post to the forge.

== Work with lint debt or failing tests <lint-debt>

Real repositories often fail `clippy` or have broken tests before you
start. `sdlc gates` handles this.

- A failing `build` blocks, because nothing can be verified without it.
- Any other failing key becomes *advisory*. Its failures stop blocking
  tasks, the `standards` critic checks that changed files add no new
  diagnostics, and the agent logs a decision and a follow-up to pay down
  the debt.

When `test` itself is advisory, the red check needs `test_focused`. Set it,
or the red-green guarantee is lost for that project.

== Migrate to a new language or framework <migrate>

Use `rewrite` mode for any reimplementation: Go to Rust, Python to Rust,
GPUI to egui, one ORM to another.

#say[Use the sdlc skill in rewrite mode. Port this service from Go to Rust.
Keep every endpoint and error identical, and aim for 10x throughput.]

#say[Use the sdlc skill in rewrite mode. Move the UI from GPUI to egui. Every
screen and shortcut must keep working.]

The original must sit inside the project tree, so agents can read and run
it. An in-place migration already has it. For an original in another
repository, commit a copy under `legacy/` first.

Before any epic is drafted, two plans are written:

- `specs/migration/`, by the `migration-architect`. Its `INDEX.md` holds the
  *strategy*: replace in steps with both running, or at once. Next comes the
  *translation map*, such as goroutines to tokio tasks or GPUI entities to
  app state drawn each frame. Then the *inventory*: every observable
  behavior of the original, from commands, flags, and endpoints to errors,
  exit codes, and screens, split into one file per area under
  `inventory/` so it can be written in parallel. Each item has a fate:
  `port`, `replace`, or `drop`. Last come the parity approach and the
  *cutover*.
- `specs/PERF.md`, by the `perf-architect`, with the original as the
  reference to beat.

`sdlc status` keeps the spec phase open until every `port` and `replace`
item is owned by a task's `ports` list, and every `drop` and `replace` item
has a reason. Nothing disappears without a decision.

Tasks that port behavior are test-first, and their oracle is the original.
The test author runs the original to record fixtures, runs both side by
side, or generates inputs and compares. For a GUI it records screenshots
and scripted interactions of every screen. The `parity` critic checks each
ported item against the original, and `design` rejects code that keeps the
source language's habits. The last epic switches over and deletes the
original. The details are in `references/migration.md`.

== Build a documentation site <docs-site>

#say[Use the sdlc skill. Add a documentation website for this project.]

The agent sets `[docs] site = "vitepress"`. A `docs-architect` writes
`specs/DOCS.md`: one idea turned into a visual identity, the palette in
light and dark, three Fontsource fonts, a hand-drawn SVG logo, a signature
component, the site map, and how examples are verified. The site lives in
`docs/` and runs on VitePress with bun. Tasks with `area: docs` build it and
are reviewed by the `docs` and `visual` critics. The `docs` and
`docs_verify` gate keys keep the site building and every example working.
The conventions are in `references/docs-site.md`.

== A folder of many repositories <workspace>

Some platforms live in many repositories side by side. Set the folder up
once:

```sh
sdlc init --workspace --mode review
```

This finds every repository in the folder, lists them largest first under
`[workspace] repos` in the folder's config, and gives each one its own
`.sdlc/` with the same settings. Repositories that already have `.sdlc/`
keep it. Then one prompt in the folder runs everything:

#say[Use the sdlc skill. Review every repository in depth, then what
crosses repositories, then research which features or improvements to
build next.]

`sdlc status` in the folder lists each repository's phase and reports
`repos` until all of them are done or blocked. The orchestrator spawns one
repository orchestrator per repository, `[workspace] parallel` at a time,
and each one runs that repository's own cycle with its own researchers and
verifiers. When every repository is finished, the folder runs its own
cycle: an orientation built from the repositories' maps, a review of
contracts between services, SDKs against the services they call, auth and
tenancy across repositories, and duplicated logic, and then the research,
which cites every repository's review.

#warn[Each repository orchestrator runs up to `[harness] max_concurrent`
agents. Raise the harness's own limit to `parallel` times that, such as
`[agents] max_running` in kage, or the repositories wait on each other.]

== Run tasks in parallel <parallel>

With jj, tasks run side by side. `[harness] parallel_tasks`, 3 in a new
config, sets how many. Status reports the `tasks` phase and lists the
tasks that may run now: their dependencies are committed and their scopes
do not overlap any running task. The orchestrator gives each one its own
task orchestrator, which starts the run with
`sdlc new-run T --task <id> --workspace`. That creates a jj workspace in
`.sdlc/ws/<task>/`, where the test author, the builder, and the gate
commands work.

`sdlc record-commit` lands each commit on the project's line, one task at
a time under a lock, and removes the workspace. A task whose files the line
changed since it started is refused with the rebase command, and its review
runs again on the new base. The close run reviews the epic as a whole, so
cross-task breakage is still caught.

The task splitter shapes tasks for this. Edits to shared files, such as a
module registry or a manifest, go in one early scaffold task the others
depend on. A new workspace builds from cold, so slow builds may want a
shared cache directory in `[commands]`. With git, tasks run one at a time.

When several epics wait for spec review, status lists them all and the
orchestrator reviews them at once.

== Large repositories and monorepos

- Snapshots record the base revision and hash only what changed. On LLVM,
  with 193,000 tracked files, a snapshot takes about a second.
- The orientation is a directory with one file per module, so each task
  loads only the modules it touches. The migration inventory is split by
  area for the same reason.
- For deep review, ask for one run per module, or let the agent split by the
  orientation's module map.
- Keep tasks small. A task touching many modules gets slow, noisy reviews.
  The task splitter is told to split anything that cannot be committed
  alone.

== Make receipts unforgeable <notary>

Every gate result is a receipt with a log hash. An agent with a shell could
still write a fake one. The notary makes that impossible. Start it in your
own terminal, outside any sandbox:

```sh
python3 ~/.config/kage/skills/sdlc/bin/sdlc notary ~/src/project
```

It creates an Ed25519 key in `~/.local/state/sdlc/notary/` and serves the
project, or every repository in a workspace folder. From then on:

- `sdlc run` and `sdlc gates` go through the notary. It runs them in a
  sandboxed runner that cannot see the key, and signs each receipt.
- Every check demands a valid signature. A hand-written or edited receipt
  makes the round rerun.
- If the commands in the config change, the notary refuses to run them
  until you restart it. You approve each change that way.
- If the notary is down, agents stop and ask you to start it.

Set up the two sandboxes once:

+ Copy `sdlc/templates/bailey-runner.toml` to
  `~/.config/bailey/profiles/sdlc-runner.toml`. Grant the toolchains your
  builds use. The home is private inside it, so the key stays hidden.
+ Merge `sdlc/templates/bailey-agent.toml` into the config you run the
  agent with. Keep the skill pack and `.sdlc/config.toml` read-only there.

Without the agent sandbox, the signatures still stop casual shortcuts, but
an agent could edit the checks themselves. `sdlc notary DIR --forget`
returns a folder to unsigned receipts.

== git, jj, or no VCS

The script detects the VCS on every call, with `jj root` first and then
git, and never mixes the two.

- *jj:* if `snapshot.auto-track` is not `all()`, new files must be tracked
  with `jj file track` before each snapshot. `status` warns about this.
- *git:* untracked files count as changes, so new files are reviewed and
  committed without extra steps.
- *No VCS:* orientation, review, and specs work. Tasks, commits, and epic
  close need a VCS. Run `jj git init` first.

== Drive one phase by hand

Every phase skill can be invoked directly, and every script command can be
run by hand. That is useful for inspecting state or debugging a stuck round.

```sh
sdlc status                                   # phase, target, warnings, task table
sdlc check-report .sdlc/runs/T0004-e01-t03/round-02/correctness.md
sdlc reconcile .sdlc/runs/T0004-e01-t03/round-02
less .sdlc/runs/T0004-e01-t03/round-02/RECONCILED.md
```

`RECONCILED.md` has a human-readable body: open items with their fixes,
pending arbitration, follow-ups, missing reports, and every validation
error. `OPEN.md` beside it is the short list children read instead: the
open items, what needs arbitration or your answer, invalid and missing
reports, and unverified findings.

= What you review as a human

The pack runs on its own, but a few files are written for you.

#table(
  columns: (auto, auto, 1fr),
  [File], [When], [Why],
  [`config.toml`], [once, at configure], [Confirm the gate commands. Everything rests on them.],
  [`BRIEF.md`], [at the start], [Check that the acceptance criteria say what you mean.],
  [`specs/`], [optional, after spec review], [Skim the epics and task scopes for a large project.],
  [`DECISIONS.md`], [any time], [Every choice made without asking, with how to undo it.],
  [`BLOCKED.md`], [when told], [The questions only you can answer.],
  [`FOLLOWUPS.md`], [at epic close], [Non-blocking findings and their triage.],
  [`retro/RETRO.md`], [at cycle end], [What worked, what cost the most, and what to change next cycle.],
  [the commits], [at the end], [One semantic commit per task, already reviewed.],
)

= Command reference

All commands accept `--root <dir>`. Without it, the project root is the
nearest directory that holds `.sdlc/config.toml`. Exit code 0 is success,
1 is a failed check, and 2 is an error such as a missing file or a refused
action.

#table(
  columns: (auto, 1fr),
  [Command], [Purpose],
  [`init`], [Create `.sdlc/` with its `.gitignore` first, then the config, brief, and logs. `--mode` sets the mode in the new config. `--workspace` sets up a folder of repositories and each repository in it.],
  [`status`], [Print the phase, target, next action, the `doc:` line of the phase, the target round's progress as `run:`, `gates:`, `reports:`, `verifiers:`, and `verdict:`, `confirm: yes` in the configure phase, spec problems, warnings, and the task table.],
  [`config-sha`], [Print the config hash that reports carry.],
  [`base`], [Print the clean revision a task or epic starts from. Refuses a dirty working copy.],
  [`new-run KIND`], [Create the next run with `round-01`. `--task` for `T`, with `--workspace` to run it in its own jj workspace. `--epic` for `S` and `X`. `--slug`, `--subject` for `R`. `--since REV` for `R` and `O`: the subject is the files changed since that revision.],
  [`new-round RUN`], [Open the next round after `REWORK`. `--reopen` also allows it after a failed commit gate, a park, or a config change.],
  [`snapshot ROUND`], [Freeze the round and print the baseline hash and the roles to spawn. In task, close, spec, and dossier runs it copies every subject file into the round and, from round 2, writes `delta.patch`. After critics have reported once, it spawns only the instances with open items plus one delta reviewer.],
  [`packet ROUND INSTANCE`], [Write the packet file of one child of a round. The child's prompt is one line that names it.],
  [`freeze FILE PATHS`], [Hash test files. With `--check`, report any that changed.],
  [`run OUT KEY`], [Run a `[commands]` key and write logs and receipts. `--filter`, `--repeat N`. `--dep CMD` adds a dependency. Under the notary, the notary runs it.],
  [`gates`], [Run every gate key on the base revision and write `VERIFY.md`.],
  [`check-report FILES`], [Validate reports and print every problem in each. Quotes frontmatter values that start with a backtick, which YAML cannot read bare.],
  [`reconcile ROUND`], [Validate the round, decide the verdict, write `RECONCILED.md` and the short `OPEN.md`, and append follow-ups and assumed questions. `--drop INSTANCE` goes on without an instance that failed twice.],
  [`usage [ROUND] [INSTANCE]`], [Record one spawn's tokens with `--in N --out N --cache-read N`, or print a round's totals, or the cycle's totals per run kind and role.],
  [`review-report ROUNDS`], [Render the final rounds of one or more completed review runs into `.sdlc/review/`, with a copy in each run's `FINAL/`.],
  [`new-cycle --mode MODE`], [Archive the finished cycle and start the next piece of work. `--force` archives unfinished tasks too. A cycle that committed code keeps the orientation and marks it stale.],
  [`quick --subject SUBJECT`], [Write a one task spec from the brief in quick mode. `--file GLOB` scopes the task, `--risk TIER` picks the critics.],
  [`retro`], [Write `.sdlc/retro/DATA.md` with the cycle's numbers for the retro author.],
  [`spike NAME`], [Create a disposable checkout under `.sdlc/tmp/` for a prototype. `--drop` removes it.],
  [`set FILE key=value`], [Change frontmatter in a task, epic, or PR draft. Accepts a task or epic id in place of a path.],
  [`handoff`], [Write `.sdlc/HANDOFF.md` from status. Each `--notes TEXT` becomes one bullet for the next session.],
  [`pr-status DRAFT`], [Run the `[pr] status` command of an open draft, or `[pr] comments` with `--comments`, into the draft's next numbered log.],
  [`park TASK`], [Set a task's work aside, mark it blocked, and print the restore command.],
  [`tmp [NAME]`], [Print a fresh scratch directory under `.sdlc/tmp/`. `--clean` removes them all.],
  [`lint-prose FILES`], [Check Markdown files against the writing rules in `style.md`.],
  [`check-commit TASK`], [Run the commit gate and print the exact commit command on success.],
  [`record-commit TASK`], [Verify the new commit against the review, mark the task committed, and write `VERIFICATION.md`. For a task in a workspace, land the commit on the project's line first and remove the workspace.],
  [`check-install DIR`], [Verify an installed pack.],
  [`notary [DIRS]`], [Serve signed runs to sandboxed agents. Run it yourself, outside the sandbox. `--sandbox` names the runner wrapper. `--forget` stops requiring signatures. See @notary.],
)

= Troubleshooting

#table(
  columns: (1.15fr, 1fr),
  [Message], [Meaning and fix],
  [`working copy has changes ... Set them aside first`], [A task must start clean. Commit or stash your own work, or let the agent park the previous task.],
  [`the project's line changed ... since this task started`], [Another task landed changes to the same files. Run the printed rebase in the workspace and review the task again.],
  [`parallel tasks need jj workspaces`], [Set `parallel_tasks = 1` with git, or use jj.],
  [`a NEEDS_USER ruling needs assume`], [The arbiter must name the reversible choice the run proceeds on.],
  [`counted as minor`], [In `FOLLOWUPS.md`: the finding had no scenario or proof, or it was new and outside the change since the last round. It does not block.],
  [`quote does not match ... The quote is at line N`], [The line number is off. Use the line the validator names.],
  [`... changed after the snapshot`], [A file changed after `snapshot`. Edits belong to the next round.],
  [`coverage.paths misses subject files`], [The critic did not cover every changed file. It must read and list them.],
  [`baseline must be ...` or `config_sha must be ...`], [The report is from another round, or the config changed. Rewrite it with the printed values.],
  [`a new round follows REWORK only`], [Use `--reopen` after a failed commit gate, a park, or a config change.],
  [`the command modified reviewed files`], [A gate command, often a formatter, rewrote code. The change goes to the next builder round.],
  [`files outside the task scope`], [The builder touched more than planned. It lists `scope_additions` with reasons, and the agent adds accepted ones to the task.],
  [`manifest changed without an sdlc run --dep receipt`], [A manifest was hand-edited. Undo it and add the dependency with the package manager through `sdlc run --dep`.],
  [`frozen test changed without an upheld dispute`], [The builder edited a frozen test. It must restore the test and use `test_disputes` instead.],
  [`test_first task has no failing red run recorded`], [The red check never ran or never failed. Run it before building.],
  [`subject mentions a spec, task, finding, or run id`], [Rewrite the commit subject as the underlying fact.],
  [`a critic model has no different verifier model`], [A warning. Add a verifier model that differs from every critic model.],
  [`model must be ...`], [The report was written by, or labeled with, the wrong model. Use the model `snapshot` assigned.],
  [`... is not a role instance in roles.txt`], [With an ensemble, reports go to `<role>@<model>.md`. Use the file name the message suggests.],
  [`jj snapshot.auto-track is ...`], [Track new files with `jj file track` before each snapshot.],
  [`the notary is not running`], [Start `sdlc notary` for the project in your own terminal. Agents never work around it.],
  [`... restart it to accept the change`], [The commands changed since the notary started. Restart it if you made the change.],
  [`not signed by the notary`], [The receipt was written without the notary, or before it started. Rerun the command.],
  [`... the tree did not match the snapshot`], [Files changed between the snapshot and the command. Start a new round.],
  [`... changed after its package-manager command`], [A manifest was edited by hand after `sdlc run --dep`. Undo the edit and add the dependency with the package manager.],
  [`... re-froze tests without an upheld test dispute`], [Frozen tests change only after the arbiter upholds a `test_disputes` entry.],
  [`only sdlc record-commit marks a task committed`], [Commit with the command `check-commit` prints, then run `record-commit`.],
  [`the commit holds files that were never reviewed`], [Undo the commit and commit only the reviewed paths, as `check-commit` printed them.],
  [`the tree changed after the snapshot`], [Something edited files after the round froze. Start the next round from the current tree.],
  [`"..." is filler or vague`], [Replace the phrase with the specific fact. Put code in backticks.],
  [`replace the semicolon with two sentences`], [Split the sentence. Dashes get the same message.],
  [`N words, the limit is M`], [Shorten the field. Long reasoning goes in the report body.],
  [`approach is required`], [The builder report must state the root cause and how the change fits.],
  [`each limitation needs what and the constraint`], [Name the constraint, or remove the limitation.],
  [`PERF.md is required`], [Rewrite mode or brief targets need the performance plan first.],
  [`DOCS.md is required`], [A documentation site needs its plan before the epics.],
  [`migration/INDEX.md is required`], [Rewrite mode needs the migration plan before the epics.],
  [`review finding ... has no owner`], [Audit mode: put the key in a story's `source_findings`, or defer it with a reason in a change record.],
  [`the base revision moved after the snapshot`], [A commit landed after the snapshot. Start a new round.],
  [`INV-... is port but no task ports it`], [Add the id to a task's `ports`, or change its fate with a reason.],
  [`INV-... is drop and needs a note`], [Say why the behavior is dropped, and log the decision.],
  [`a task that ports behavior needs test_first`], [Porting tasks prove parity with failing tests first.],
)

= Files <files>

#table(
  columns: (auto, auto, 1fr),
  [Path in `.sdlc/`], [Written by], [Contents],
  [`config.toml`], [you, the agent], [Project configuration.],
  [`BRIEF.md`], [the agent], [The request, non-goals, acceptance, constraints.],
  [`HANDOFF.md`], [script], [Kit path, phase, latest round and reports, and the notes recorded by `sdlc handoff --notes`.],
  [`orientation/`], [the agent], [The verified repository map: `INDEX.md`, journeys, risks, one file per module, and `stale.json` after `sdlc new-cycle` marked the map stale for a revision.],
  [`review/`], [script, the agent], [The latest deep review: `INDEX.md` plus one file per area.],
  [`cycle.json`], [script], [The cycle number and the first free epic id.],
  [`research/`], [script, the agent], [Research mode: `evidence/`, `spikes/`, the arena's `candidates/`, `OPTIONS.md`, `ROADMAP.md`, and `DECISION.md`. Kept across cycles.],
  [`archive/NNN/`], [script], [Finished cycles moved aside by `sdlc new-cycle`.],
  [`VERIFY.md`], [script], [Baseline gate results, with advisory and blocking keys.],
  [`DECISIONS.md`], [the agent], [Choices made without asking.],
  [`QUESTIONS.md`], [script, the agent], [Questions the run went past, each with the assumption it proceeds on. Mark one `- [x]` when you answer it.],
  [`ws/<task>/`], [script], [A parallel task's jj workspace, removed when the task lands.],
  [`FOLLOWUPS.md`], [script, the agent], [Non-blocking findings and their triage.],
  [`BLOCKED.md`], [the agent], [Parked work and what it needs.],
  [`gates/`], [script], [Baseline logs and receipts.],
  [`pr/`], [script, the agent], [Local PR drafts, and the `status-N.log` and `comments-N.log` files `sdlc pr-status` writes under `<draft>/`.],
  [`tmp/`], [script, agents], [Scratch space. Removed by `sdlc tmp --clean` after each commit.],
  [`specs/`], [the agent], [`INDEX.md`, `migration/`, `PERF.md`, `DOCS.md`, change records, and one directory per epic with stories, tasks, and verification records.],
  [`retro/`], [script, the agent], [`DATA.md` with the cycle's numbers, written by `sdlc retro`. `RETRO.md`, written by the `retro-author`.],
  [`runs/<run>/run.json`], [script], [Run kind, subject, task or epic.],
  [`runs/<run>/round-NN/`], [script, agents], [Snapshot, subject, roles, diff, the subject copies under `files/` and `delta.patch` from round 2, receipts and their notary signatures, packet files, reports, verifier checks, arbiter rulings, `RECONCILED.md`, `OPEN.md`, and `usage.json`.],
)

The shared contracts live in the `sdlc` skill directory:

- `references/loop.md`: the round lifecycle and how verdicts are decided.
- `references/bar.md`: the bar every child is held to, copied into packets.
- `references/schema.md`: every report field the validator checks.
- `references/roles.md`: the role catalog, model groups, and contracts.
- `references/gates.md`: VCS rules, gates, the commit gate, dependency
  policy, and the engineering standard.
- `references/layout.md`: the file tree, ids, ownership, and state machines.
- `references/templates.md`: templates for every file the agent writes.
- `references/style.md`: the writing rules, banned phrases, and word limits.
- `references/docs-site.md`: how documentation sites are built and judged.
- `references/migration.md`: strategy, translation map, inventory, parity,
  and cutover for rewrites.

= Glossary

/ Advisory key: A gate key that already failed on the baseline. It no longer blocks, but critics check that changed files add no new diagnostics.
/ Arbiter: The role that gives one final ruling on an uncertain, repeated, or disputed finding.
/ Baseline: The revision a task starts from, and the gate results recorded on it.
/ Finding key: `<instance>#F001`, unique within a round.
/ Instance: One role on one model, such as `correctness@model-a`. Without an ensemble, the instance is the role.
/ Fix loop: A run that changes its subject until no blocking finding remains.
/ Floor proof: A profile plus a lower bound for the work, required before a performance target may be missed.
/ Inventory: Every observable behavior of the original in a rewrite, each with a fate of port, replace, or drop.
/ Parity test: A test whose expected result comes from running the original system.
/ Gate key: Any `[commands]` key except the tool keys `test_focused`, `mutate`, `e2e`, `bench`, and `size`.
/ Park: Moving a blocked task's work out of the working copy so other tasks can run.
/ Packet: The file `sdlc packet` writes for one child of a round. The child's prompt is one line naming it.
/ Proof: A command and its output attached to a finding. The verifier runs the command from the project root and compares the output.
/ Quick mode: The mode that ships one small task from the brief with `sdlc quick`, with no orientation, spec review, or close run.
/ Receipt: The JSON record `sdlc run` writes for every command, with the exit code and log hash.
/ Red run: The test run before implementation that must fail.
/ Research loop: A run that settles what is true without changing anything.
/ Kill criteria: Results that mean a roadmap phase should stop or change course.
/ Spike: A disposable prototype that ports one representative module to measure the real cost of an option.
/ Snapshot: The hashed state of every file at the start of a round's review.
/ Stale marker: `orientation/stale.json`, written by `sdlc new-cycle` after a cycle that committed code. It names the revision the next orientation run covers.
/ Subject: The files under review in a round.
