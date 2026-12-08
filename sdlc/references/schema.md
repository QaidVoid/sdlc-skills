# Report schema

Every subagent writes one Markdown file with YAML frontmatter. The
frontmatter is the contract that `sdlc check-report` and `sdlc reconcile`
read. The body holds reasoning that does not fit in fields.

Before returning, every child runs `python3 $KIT/bin/sdlc check-report
<its report>` and fixes every error it prints. A report that fails
validation does not count, whatever its status says.

Every prose field and the report body follow `style.md`. The validator
rejects banned phrases, dashes and semicolons used as clause joiners, and
text over the word limits. Put code, paths, and commands in backticks, where
the style checks do not apply.

## Common keys

```yaml
---
schema: sdlc-report/2
run: T0003-e01-t02
round: 1
kind: critic
role: correctness
baseline: <sha printed by sdlc snapshot>
config_sha: <sha printed by sdlc config-sha>
status: FINDINGS
model: <assigned model, required when the round assigned one>
notes: <short closing statement, required when status is BLOCKED>
---
```

- `run` is the run directory name. `round` is the round number as an
  integer.
- `kind` is one of `scout`, `researcher`, `critic`, `verifier`, `arbiter`,
  `builder`, `test-author`.
- `role` comes from `roles.md`. Verifiers use `v-<role>`. Builders,
  test authors, and the arbiter use their kind as the role.
- `baseline` is required for every kind except `builder` and `test-author`,
  which write before the snapshot.
- `model` must equal the model the script assigned: the instance's model
  for scouts, researchers, and critics, the instance's verifier model for
  verifiers, and the round's rotated model for builders, test authors, and
  the arbiter. The report file is `<instance>.md`, as listed in
  `roles.txt`.

| Kind | Allowed status |
| --- | --- |
| scout, researcher | COMPLETE, BLOCKED |
| critic | CLEAN, FINDINGS, BLOCKED |
| verifier, arbiter, builder, test-author | COMPLETE, BLOCKED |

A critic is CLEAN only with an empty `findings` list. BLOCKED means the
agent cannot proceed without something only the user can supply. Say what in
`notes`.

## Findings

Scouts, researchers, and critics report findings.

```yaml
findings:
  - id: F001
    severity: major
    claim: <one sentence>
    ref: src/parse.rs:42
    quote: "let end = start + len;"
    impact: <why it matters here>
    fix: <concrete change>
    scenario: <the input or state, and the wrong result it produces>
    proof: {command: <one line>, output: <what it prints>}
coverage:
  paths: [src/parse.rs, src/lexer/]
  dimensions: [edge cases, error paths]
checks:
  - .sdlc/runs/T0003-e01-t02/round-01/checks/test-1.receipt.json
previous:
  - {id: F001, status: fixed}
```

| Severity | Use for |
| --- | --- |
| `critical` | Wrong results, data loss, a security hole, a crash on a normal path. |
| `major` | Wrong behavior on a realistic edge case, a missing required test, a broken contract. |
| `minor` | A real defect with low impact, or a maintainability problem with a concrete cost. |
| `nit` | Style or wording. Never verified, never blocks, goes to follow-ups. |
| `info` | Scouts only. A structural fact, verified like a finding. |

`[review] block_on` decides which severities block a task or close run, by
default critical and major. `[review] doc_block_on` does the same for spec
and dossier reviews, by default critical only.

Rules the validator enforces:

- `id` looks like `F001` and is unique in the report. An issue keeps its id
  in later rounds.
- `ref` is `path:line` or `path:start-end`, at most 41 lines, and the path
  is in the round snapshot. In explore runs only, `ref` may also be an
  `https://` URL for a fact outside the repository. The quote is then text
  from that page, and the verifier opens it.
- The cited file must be unchanged since the snapshot.
- `quote` must match a line in the range, either as the whole trimmed line
  or as a substring of at least 20 characters. A multi-line quote must match
  consecutive lines. When the quote is elsewhere, the validator prints the
  right line number.
- `impact` and `fix` are required except for `info`.
- `scenario` is the concrete input or state and the wrong result it
  produces, traced through the cited lines. In a fix loop, a finding at a
  blocking severity with neither `scenario` nor `proof` counts as minor.
  From round 2, a new blocking finding that cites no line within three
  lines of `delta.patch` also counts as minor, unless it is critical with a
  proof. `RECONCILED.md` notes each finding counted this way.
- `proof` is optional. It holds a `command` and its `output` that demonstrate
  the finding. The verifier runs the command from the project root and
  compares the output before confirming. The command is one line of at most
  300 characters, and the output holds at most 2,000 characters.
- When the round has a subject, `coverage.paths` must cover every subject
  file as an exact path, a directory, or a glob.
- `checks` lists receipt paths written by `sdlc run`. A CLEAN report cannot
  cite a failing receipt unless its key is advisory.
- From round 2, a critic's `previous` must mark every finding of its role
  in the previous round's `OPEN.md` as `fixed` or `open`. An `open` entry
  must appear again in `findings` with the same id.

## Verifier

```yaml
kind: verifier
role: v-correctness
verdicts:
  - id: F001
    verdict: CONFIRMED
    reason: <why, from the code>
  - id: F002
    verdict: REFUTED
    reason: <why>
    ref: src/parse.rs:30
    quote: "if len == 0 { return Ok(()) }"
  - id: F004
    verdict: CONFIRMED
    severity: minor
    reason: <why the impact is smaller than claimed>
fixes:
  - {id: F003, verdict: FIXED, reason: <what changed>}
```

- One verdict per finding in the checked report that needs one, and none for
  the others. Verdict is `CONFIRMED`, `REFUTED`, or `UNSURE`.
- `REFUTED` needs `ref` and `quote` that contradict the claim. Any `ref` is
  citation-checked.
- One `fixes` entry per `previous` item the critic marked `fixed`. Verdict is
  `FIXED` or `NOT_FIXED`.
- `severity` is optional. It lowers the finding to the severity its
  scenario earns, and never raises it.
- In a fix loop, only a finding that counts at a blocking severity or a
  claimed fix needs a verifier. Research runs verify critical and major
  findings only. The rest stay `unverified`.

## Arbiter

```yaml
kind: arbiter
role: arbiter
rulings:
  - key: correctness#F001
    ruling: UPHELD
    reason: <decision with evidence>
    fix: <exact change>
```

- One ruling per key in `pending_arbiter` of the round's `RECONCILED.md`.
  Keys are `<instance>#<id>` or `test#<path>`.
- Ruling is `UPHELD`, `DISMISSED`, or `NEEDS_USER`. UPHELD in a fix loop
  needs `fix`. A key that has been upheld is not arbitrated again.
- NEEDS_USER in a fix loop needs `assume`, the reversible choice the run
  proceeds with. Reconcile treats it as UPHELD with that fix and records the
  question in `.sdlc/QUESTIONS.md`.

## Builder

```yaml
kind: builder
role: builder
approach: >
  The panic comes from an unchecked subtraction in `parse_range`. Validate
  the order where ranges are built, in `Range::new`, so every caller gets
  the check. No new type or flag is needed.
limitations:
  - what: Ranges over 2^53 lose precision in the JSON output.
    constraint: The public API returns JSON numbers. The brief keeps the API.
changed: [src/parse.rs, tests/parse.rs]
scope_additions:
  - {path: src/lib.rs, reason: <why the task needs it>}
dependencies:
  - .sdlc/runs/T0003-e01-t02/round-01/deps/dependency-1.receipt.json
responses:
  - {key: correctness#F001, action: fixed, note: <what changed>}
test_disputes:
  - {path: tests/parse.rs, reason: <why the test contradicts the spec>}
```

- `approach` is required: the root cause and how the change fits the
  existing design, at most 80 words.
- `limitations` lists every known limitation with the constraint that
  forces it. See the engineering standard in `gates.md`.
- From round 2, `responses` answers every key in the previous round's
  `OPEN.md`. Action is `fixed` or `disputed`.
- `test_disputes` is the only way to challenge a frozen test. The arbiter
  rules on it.

## Test author

```yaml
kind: test-author
role: test-author
tests: [tests/parse.rs]
filter: parse_
covers: [AC-01, AC-02]
```

`filter` is required when `[commands] test_focused` is set. It selects only
the new tests.

## Receipts

`sdlc run` writes `<name>.log` and `<name>.receipt.json` with the command,
exit code, duration, log hash, config sha, and snapshot. `stale` lists files
that differed from the snapshot when the command started, `drift` the files
it changed, and `orphans` the processes it left running. Under the notary,
`<name>.receipt.json.sig` holds its signature. Never write any of them by
hand. The validator rejects a receipt whose log hash or signature does not
match.
