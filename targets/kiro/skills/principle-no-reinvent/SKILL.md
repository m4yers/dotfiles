---
name: principle-no-reinvent
type: principle
description: Reuse what the codebase already has before writing anything new. MUST load whenever about to add a helper, util, constant, type, script, error, or fixture.
---

# No Reinvent

Before adding a helper, constant, type, error, script, or fixture, search for
one that already exists: by intent and likely names, by signature, in shared
homes like `util/` or `lib/`, and in what nearby files import.

Use or extend what you find instead of writing a parallel copy, because copies
drift. Fork a near-match only when extending it would break other callers, and
say why. If nothing exists, put the new code where the same search would find
it.
