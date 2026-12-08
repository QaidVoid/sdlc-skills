# Review loop

Every review in the pack is a run made of rounds. `sdlc` does the
bookkeeping and decides each round's verdict. This file says what you do
between those commands. `$SDLC` means `python3 $KIT/bin/sdlc`.

## Run kinds

| Kind | Skill | Loop | Subject |
| --- | --- | --- | --- |
| `O` | sdlc-orient | research | the whole repository, or the changes since a revision |
| `R` | sdlc-review | research | the whole repository, a path set, or changes since a revision |
| `E` | sdlc-research | research | the repository, or a path set, with URLs allowed as evidence |
| `D` | sdlc-research | fix | the decision dossier: options, roadmap, and spike reports |
| `S` | sdlc-spec-review | fix | one epic's spec files and `INDEX.md` |
| `T` | sdlc-task | fix | the working-copy change for one task |
| `X` | sdlc-close | fix | everything an epic changed since its base revision |

A research loop settles what is true. Every finding ends confirmed, refuted,
or as an open question. It never changes the subject and never blocks on
what it finds.

A fix loop changes the subject until no confirmed finding with a blocking
severity remains, or its rounds run out. Task and close runs block on
`[review] block_on` for `rounds_max` rounds. Spec and dossier reviews block
on `doc_block_on`, critical by default, for `doc_rounds_max` rounds, 2 by
default.

A fix loop converges because each round asks less than the one before. Round
1 reviews the subject with the full panel. Later rounds re-check the open
items and review only the change since, and a new finding outside that
change cannot block unless it is critical and proven. `$KIT/references/bar.md`
holds the rules each child gets in its packet.

## One round

1. `$SDLC new-run <kind> ...` creates the run and `round-01`.
   `$SDLC new-round <run>` opens the next round after REWORK.
2. In a fix loop, make the change first. A builder writes code, or you edit
   spec files.
3. `$SDLC snapshot <round>` writes `snapshot.json`, `subject.txt`,
   `roles.txt`, `assign.json`, and a copy of each subject file under
   `files/` for task, close, spec, and dossier runs, with `diff.patch` for
   task and close runs. From round 2 it also writes `delta.patch`, the
   unified diff from the previous round's copies to the working copy, and
   prints its path. Spec and dossier critics read the frozen copies, so an
   edit during the round does not spoil it. After critics have reported
   once, `roles.txt` holds only the instances with open items plus one
   reviewer of the delta.
   `snapshot.json` holds the base revision, the working-copy changes, and
   hashes of the changed files. Unchanged tracked files are checked against
   the base revision instead, so a snapshot stays small in a large
   repository. The command prints the baseline sha, each role instance with its model and verifier
   model, and the arbiter model. The subject is frozen from here.
   Any further edit belongs to the next round.
4. In task and close runs, run the gates into `<round>/checks` with
   `$SDLC run`. If a gate fails, skip the critics and go to step 7.
5. For every instance in `roles.txt`, run `$SDLC packet <round> <instance>`.
   Spawn the instances at once with their assigned models, respecting
   `[harness] max_concurrent`, each with a prompt of one line that names its
   packet path and says to do what it says. Each writes
   `<round>/<instance>.md`. From round 2, each critic gets the open items
   and `delta.patch`. It re-checks each open item of its role and reviews
   only the delta for new problems. Its packet says so.
6. Run `$SDLC packet <round> v-<instance>` for each report that needs a
   verifier. Spawn one verifier per report on the verifier model assigned to
   that instance, with the same one-line prompt. Each writes
   `<round>/verify/<instance>.check.md`.
7. Run `$SDLC reconcile <round>` and act on the verdict. It writes
   `<round>/RECONCILED.md`, which the script reads, and `<round>/OPEN.md`,
   a short list of the open items, what needs arbitration or the user, the
   invalid or missing reports, and the unverified findings. Read `OPEN.md`
   to know what to do next.

| Verdict | Action |
| --- | --- |
| `RERUN` | Respawn each listed missing or invalid role with the validator errors. Same round, same path. After two failed respawns of one instance, run `$SDLC reconcile <round> --drop <instance>` and go on without it. Its open items from earlier rounds stay open. |
| `ARBITRATE` | Run `$SDLC packet <round> arbiter` and spawn one arbiter with the same one-line prompt. It reads `RECONCILED.md`, the reports it names, and the builder's report, and writes `<round>/arbiter.md`. Reconcile again. |
| `REWORK` | Open the next round and change the subject to resolve every item in the `Open` section of `OPEN.md`. |
| `NEEDS_USER` | Park the subject: `$SDLC park <task>` for a task, `$SDLC set <epic> status=blocked` for an epic. Record what is needed in `.sdlc/BLOCKED.md` and move on to other work. |
| `BLOCKED` | The rounds ran out with a critical item or a failing gate still open. Park the subject as for NEEDS_USER. Other open items at the last round become follow-ups and the round is COMPLETE. |
| `COMPLETE` | Write the phase output. |

## How reconcile decides

- A nit goes to follow-ups without verification.
- A blocking finding counts as minor when it has neither `scenario` nor
  `proof`. From round 2, a new blocking finding counts as minor when it
  cites nothing within three lines of `delta.patch`, unless it is critical
  with a proof. A verifier may lower a severity too.
- In a fix loop, a report needs a verifier only for a finding that counts at
  a blocking severity, or for a fix it claims. Research runs verify critical
  and major findings. Other findings stay `unverified` and go to follow-ups.
- Each verified finding takes its verifier's verdict. An arbiter ruling
  overrides it.
- The arbiter is needed for every UNSURE verdict. In fix loops it is also
  needed for a blocking finding still open after a rework round, a finding
  the builder disputes, and every test the builder disputes. Each key is
  arbitrated once. An UPHELD fix must be applied as written.
- A report with status BLOCKED makes the round NEEDS_USER. A NEEDS_USER
  ruling in a fix loop carries `assume`, and counts as UPHELD with that fix.
  Reconcile adds the question to `.sdlc/QUESTIONS.md` and the run goes on.
  In a research loop, NEEDS_USER rulings become open questions in the phase
  output.
- When the last round allowed still has open items, the critical ones make
  it BLOCKED. Otherwise they go to follow-ups with a note and the round is
  COMPLETE.
- A failing receipt in `<round>/checks` for a gate key, `test_focused`, or
  `e2e` in close runs, is a critical open item unless the key is advisory.
- A receipt whose command rewrote reviewed files, or a tree that changed
  after the snapshot, is a critical open item in a fix loop. A research
  loop survives commits, because citations are read at the snapshot
  revision. It parks only when a file the snapshot hashed has changed.
- A receipt that is stale, unsigned under the notary, or signed for other
  bytes is invalid, and the round reruns.
- Verdicts use the `block_on` and `rounds_max` frozen in the snapshot.
- Open items are confirmed findings with a blocking severity. When a role
  did not report this round, because a gate failed and critics were
  skipped, its open items from the previous round stay open.
- A DISMISSED key stays refuted in later rounds, whatever the critic says.
- Task and close rounds need a valid receipt in `<round>/checks` for every
  gate key, for `test_focused` when the task has tests, and for `e2e` in
  close runs. A missing receipt makes the round RERUN.
- Confirmed or unverified non-blocking findings and nits are appended to
  `.sdlc/FOLLOWUPS.md` on every verdict except RERUN and ARBITRATE. The line
  of an unverified finding says `unverified` after its severity.

Reconcile is the only judge of a round. Do not override its verdict. When
you believe a finding is wrong, the remedy is the arbiter.

When several instances report the same defect, each keeps its own key. The
`also` column of the Open table in `RECONCILED.md` lists the other keys that
cite the same line. The builder fixes it once, and every critic marks its
own key fixed in the next round. A defect that several models found
independently deserves extra care.
