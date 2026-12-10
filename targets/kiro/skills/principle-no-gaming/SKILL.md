---
name: principle-no-gaming
type: principle
description: Fix the code, not the test, when a test fails. MUST load whenever a test fails or the agent is about to change a test, its inputs, or its assertions.
---

# No Gaming

When a test fails, fix the code. Shrinking inputs, loosening assertions,
skipping cases, disabling the test, or copying actual output into the expected
value only hides the failure.

Change a test only when you can show it contradicts the requirement it was
written for (commit message, design doc, nearby tests), and show the operator
that evidence first. Without it, the test is right.
