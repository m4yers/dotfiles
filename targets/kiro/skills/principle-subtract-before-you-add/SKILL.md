---
name: principle-subtract-before-you-add
type: principle
description: Remove dead weight before building on top of it. MUST load whenever sequencing an addition, refactor, or rewrite.
---

# Subtract Before You Add

Remove before you build: dead code, redundant checks, stub references, unused
options. Reach a minimal working version before polishing, design for how the
code is actually used, and add no validation beyond what the spec asks for.

Delete docs or prompt sections that add nothing new rather than leaving stubs,
and leave the system simpler than you found it.
