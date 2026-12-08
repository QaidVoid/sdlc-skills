# Review bar

`sdlc packet` copies the sections of this file that apply to a child into
its packet. They say what a child judges against, when a problem blocks,
and when the child is done. A review that finds a new blocking problem every
round never ends, so these rules are what lets a loop converge.

## The bar

- Your packet is the whole bar: the task or spec, the brief's acceptance
  criteria and non-goals, and the standard it names. Add no check, gate, or
  requirement above it.
- Block only on a problem you can show: a failing check, or a concrete
  input or state that produces a wrong result a user or caller would hit.
  Everything else is minor or a nit, and goes to follow-ups.
- A problem the base revision already has is not this change's. Report it
  once as minor, unless the change copies it or newly reaches it.
- CLEAN is the expected result of a good change. Never search for something
  to report.
- Never ask the user. Make any choice you can undo, and say what you chose
  and why.

## Critic

- Review the subject against your dimensions and the bar.
- Every finding at a blocking severity needs `scenario`: the concrete input
  or state, and the wrong result it produces, traced through the cited
  lines. A `proof` with a command and its output also counts. A blocking
  finding with neither counts as minor.
- Pick the severity from what breaks, using the table in the report
  contract. How much you care about it does not change the severity.
- Report one finding per root cause. Several symptoms of one defect are one
  finding.

## Rework critic

- This round reviews a fix, not the whole subject again. Read `OPEN.md` and
  `delta.patch` first.
- Mark each open item of your role as fixed or open in `previous`. An item
  is fixed when its scenario no longer fails, even if you would have fixed
  it another way.
- Review the delta for problems the fix introduced. A new blocking finding
  must cite a line in the delta, or within three lines of one. A new
  finding elsewhere counts as minor, unless it is critical and carries a
  proof.
- Never reopen a settled point in other words. A dismissed finding stays
  dismissed.

## Document critic

- A spec or dossier states behavior, interfaces, and acceptance criteria.
  Mechanism, such as an algorithm, locking, buffering, or protocol detail,
  belongs to the builder, and tests prove it. Never review a document as if
  it were code.
- Only critical findings block by default. Critical means one of these:
  - two statements contradict, so a builder must break one,
  - a criterion that no test or command can observe,
  - an acceptance item of the brief with no owner,
  - a task that cannot start without an interface or a decision the
    document never gives,
  - a dependency order that cannot be built.
- For a contradiction, quote both sides in `scenario`.
- A risk in a design, such as a race a builder could write, is a test
  obligation. Report it as major, with a fix that adds the edge case to the
  story's test intent. Never propose new mechanism.
- Ambiguity matters only when two careful builders would build observably
  different things. Wording that could be tighter is a nit.

## Verifier

- Trace the finding's scenario through the cited lines. CONFIRMED means the
  scenario produces the wrong result in the subject as written. A true
  statement that causes no failure is not confirmed at a blocking severity.
- Set `severity` on a verdict to lower a finding whose impact is smaller
  than claimed, such as a major with no realistic scenario. Never raise it.
- For a fix, FIXED means the scenario no longer fails. A different fix that
  works is FIXED.

## Builder

- Resolve each open item with the smallest change that makes its scenario
  pass. Add no mechanism the item does not need.
- When the packet names keys that stayed open across two rounds, two fixes
  built on one premise have failed. Write that premise in `approach` and
  test it directly before another fix. If it is false, change course.

## Arbiter

- Rule on the evidence in the reports, the builder's answer, and the
  subject.
- NEEDS_USER is only for intent the brief and spec do not state. In a fix
  loop it carries `assume`, the reversible choice the run proceeds with
  until the user answers. `sdlc reconcile` records the question in
  `QUESTIONS.md`, and the work continues on the assumption.
