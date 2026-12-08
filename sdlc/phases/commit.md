# Commit one clean task

Runs for one clean task after the mechanical commit gate passes.

A commit is the reviewed snapshot, byte for byte. Never use this skill for
work with open findings.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.

1. Run `$SDLC check-commit <task>`. It derives the changed paths from the
   VCS itself.
2. On FAIL, fix the cause, never the gate:
   - A missing accepted scope addition: append it to `Files in scope` as in
     `sdlc-task` step 6, then check again.
   - A bad subject: rewrite the task's `Commit subject`, then check again.
   - Anything that changes code: run `$SDLC set <task> status=implementing`
     and `$SDLC new-round --reopen <run>`, then continue `sdlc-task` at
     step 3.2 with a fresh builder whose prompt names the gate failure.
3. On PASS, run the exact commit command it printed, then read the output to
   confirm the commit was created. For a task in a workspace, the command
   starts with `cd` into it.
4. Run `$SDLC record-commit <task>`. It checks the commit against the
   subject and the reviewed files, sets the task to `committed`, and writes
   `VERIFICATION.md`. For a task in a workspace, it first lands the commit
   on the project's line and then removes the workspace. If the line
   changed the task's files since it started, it prints the rebase command.
   Run it in the workspace, set the task to `implementing`, run
   `$SDLC new-round --reopen <run>`, and continue `sdlc-task` at step 3.2.
   For any other failure, report the problem to the user. Never rewrite
   history to fix it.
5. Run `$SDLC tmp --clean` and return to `sdlc`.
