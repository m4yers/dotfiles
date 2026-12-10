---
name: principle-minimize-reader-load
type: principle
description: Shape code so a reader traces fewer layers and holds less state. MUST load whenever refactoring or reviewing code that is hard to follow.
---

# Minimize Reader Load

Shape code so a reader traces fewer layers and keeps less state in mind. Inline
wrappers and adapters that only forward, prefer returns over mutation and locals
over wider state, derive values instead of syncing copies, and state each
invariant once at the boundary.

A refactor that does not make some question about the code easier to answer
should be reverted.
