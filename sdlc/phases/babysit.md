# Babysit a published pull request

Runs when `sdlc status` reports the `babysit` phase: an open draft has a
`[pr] status` log that is newer than the draft's `triaged` key.

`$KIT` is the `sdlc` skill directory that holds this file, and is recorded in
`.sdlc/HANDOFF.md`. `$SDLC` means `python3 $KIT/bin/sdlc`.

## 1. Triage the new logs

1. Read the target draft, the `status-*.log` and `comments-*.log` files under
   `.sdlc/pr/<draft>/` that are newer than the draft's `triaged` key, and the
   epic and tasks the draft covers. Read each of
   `$KIT/references/{templates,gates}.md` only if this session has not read
   it yet.
2. For every real defect in a status log, write one fix task into the pull
   request's epic from `$KIT/references/templates.md`, with `test_first` set,
   and record the change in `.sdlc/specs/CHANGES/`.
3. When that epic is `done`, reopen it with
   `$SDLC set <epic> status=closing` so the fix tasks run through review.
4. For every comment the brief does not already cover, draft a reply into
   `.sdlc/pr/<draft>/REPLIES.md`. Agents never post to the forge: leave
   every reply for the user to post.
5. Run `$SDLC set <draft> triaged=<newest log name>`, then return to `sdlc`.
