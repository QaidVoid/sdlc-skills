---
name: sdlc-gates
description: >
  Record the executable definition of done. Runs every gate command once on
  the untouched baseline with logged receipts, marks pre-existing failures
  advisory, and writes .sdlc/VERIFY.md. Use after specs are clean and again
  whenever [commands] or [dependencies] change.
---

Follow the phase doc at `$KIT/phases/gates.md`, where `$KIT` is the `sdlc`
skill directory beside this one. Read it in full before acting.
