---
name: bug-fix
when: behaviour is wrong, a test fails, or something crashes
route: playbook
---

# Bug Fix

Reproduce the defect, find its root cause with runtime evidence, and fix it.

## Steps

1. Reproduce it yourself; if it will not reproduce, tighten conditions or
   add instrumentation until it does.
2. Ultrathink about the root cause: list hypotheses, then binary-search them
   with runtime evidence (logs, instrumentation, bisect), never guesses.
   Use skills: `principle-fix-root-causes`.
3. Confirm the mechanism with evidence before writing the fix. Use skills:
   `principle-prove-it-works`.
4. When a cheap local test path exists, write the failing test first.
   Use skills: `principle-test-behavior-not-implementation`.
5. Fix at the first place the system went wrong, with the smallest change the
   evidence justifies, and revert any change a refuted hypothesis motivated.
   Use skills: `principle-fix-root-causes`, `principle-laziness-protocol`,
   `principle-attack-the-premise`.
6. Verify the original repro now passes on the same surface; inconclusive
   counts as fail. Use skills: `principle-prove-it-works`.
7. Run the project's checks and fix code, not tests. Use skills:
   `principle-no-gaming`.
8. Commit the failing test before the fix when in a git repo, without
   pushing.

## Reply

What was broken, the root cause, the fix, and the failing-then-passing
output verbatim.
