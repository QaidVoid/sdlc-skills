# Migrations

`mode = "rewrite"` covers any reimplementation of an existing system: a new
language, such as Go to Rust, or a new framework or library, such as GPUI to
egui. A rewrite has three risks a feature does not: behavior that drifts
from the original, features that disappear without anyone deciding to drop
them, and code that keeps the old language's habits. The plan in
`specs/migration/` and the `parity` critic address all three.

Rewrite mode also requires the performance plan in `specs/PERF.md`. The
original is the reference to beat.

## Where the original lives

The original must be inside the project tree, so scouts can cite it and the
parity tests can run it. An in-place migration already has it. For an
original in another repository, copy it under a directory such as `legacy/`
in the first commit, and delete it at cutover.

## Strategy

Choose one and write down why.

- **Replace in steps.** Old and new run side by side. Each step moves one
  piece behind a boundary that both can use: a process, a protocol, an FFI
  call, or a screen. The old gates keep passing until the piece moves. Use
  this when the system is large or must keep shipping.
- **Replace at once.** The new system is built beside the old one and takes
  over in one cutover. Use this when pieces cannot run side by side, such as
  a GUI framework that owns the event loop.

Port leaves before the code that depends on them, so every task can be
tested on its own.

## Translation map

Decide once how each concept of the source maps to the target, and apply it
everywhere. Port the meaning, never the syntax. A port that keeps the
source's habits in the target's syntax is a `major` finding for `design`.

Examples:

| Source | Target |
| --- | --- |
| Go goroutines and channels | tokio tasks with `mpsc` channels, or scoped threads for CPU work |
| Go interfaces | traits, with generics on hot paths and `dyn` at boundaries |
| Go `error` values and `errors.Is` | `Result` with typed error enums, `thiserror` in libraries |
| Go zero values and nil checks | `Option`, constructors that cannot build an invalid value |
| GPUI entities, views, and `cx.notify()` | app state owned by the app struct, read by an immediate-mode draw each frame |
| GPUI actions and key bindings | an input handler that maps egui input to app commands |
| GPUI elements and styling | egui widgets and layouts, with one theme module for spacing and colors |

## Inventory

List every behavior a user or caller can observe in the original, one row
each: commands, flags, endpoints, config keys, environment variables, file
formats, exit codes, error messages, screens, and integrations. Give each
row an id, `INV-001` onward, and a fate. Split the inventory into one file
per area under `specs/migration/inventory/`, such as one per tool, library,
or screen group. A large original can have thousands of rows. Separate files
let one agent per area write them in parallel, and let each porting task
load only its area. Ids stay unique across all files.

- `port`: the same behavior in the new system.
- `replace`: different behavior on purpose. The note says what and why.
- `drop`: removed. The note gives the reason, and the decision goes in
  `DECISIONS.md`.

Every `port` and `replace` row is owned by a task through its `ports` list.
`sdlc status` blocks the spec phase until every row is owned or dropped with
a reason. Inventory ids are spec ids, so they never appear in code or commit
messages.

## Parity tests

The oracle is the original, not the spec. The test author records what the
original does and asserts that the new system does the same.

- **Recorded outputs.** A recorder runs the original over a set of inputs and
  stores its outputs, exit codes, and errors as fixtures under the tests.
  Tests run the new system on the same inputs and compare. Fixtures are
  recorded, never written by hand.
- **Side by side.** When the original still runs, a test runs both on the
  same input and compares, including errors.
- **Generated inputs.** For parsers, formats, and protocols, property tests
  generate inputs, run both, and compare. A difference is a failing case to
  keep as a fixture.
- **Screens.** For a GUI, record each screen of the original in its main
  states as screenshots, plus scripted interactions with their results. The
  new system replays the interactions. The `parity` critic compares the
  screenshots when a browser or screenshot tool exists, and the results
  always.

A `replace` row gets tests for its new behavior, plus a test that the old
behavior is gone when that matters.

Parity tests live in the new system's test suite, so `test_focused`,
`test`, the red run, and the frozen-test rule apply to them unchanged.

## Cutover

Write down the switch, the rollback, and the removal. The last epic switches
over, deletes the original and anything that only existed to run both, and
removes the old commands from `[commands]`. That config change reruns the
gates.
