---
name: sdlc-commit
description: >
  Create exactly one semantic commit for one clean task after the mechanical
  commit gate passes, then verify and record it. The gate refuses anything
  that differs from the reviewed snapshot, leaves scope, edits frozen tests,
  changes a manifest without a package-manager receipt, or breaks the
  subject rules.
---

Follow the phase doc at `$KIT/phases/commit.md`, where `$KIT` is the `sdlc`
skill directory beside this one. Read it in full before acting.
