---
name: feature
when: add or change behaviour
route: playbook
---

# Feature

Add or change behaviour with the smallest change that meets the goal.

## Steps

1. Trace the affected subsystem and read the project's AGENTS.md or README
   for conventions and check commands.
2. Search for existing code that already does part of the job and reuse or
   extend it. Use skills: `principle-no-reinvent`.
3. Name the data shape and the module boundary before writing logic.
4. Decide decomposition: one owner by default, parallel sub-agents only for
   disjoint files, logged with `$MJOLNIR_PLAN decide`. Use skills:
   `principle-guard-the-context-window`.
5. Implement the smallest change that meets the goal, removing dead code
   first. Use skills: `principle-laziness-protocol`,
   `principle-subtract-before-you-add`.
6. Add tests that assert observable behaviour. Use skills:
   `principle-test-behavior-not-implementation`.
7. Run the project's checks and fix code, not tests. Use skills:
   `principle-no-gaming`, `principle-attack-the-premise`.
8. Verify on the real artifact by running the feature. Use skills:
   `principle-prove-it-works`.
9. Commit in small ordered commits when in a git repo, without pushing
   (push is an operator stop).

## Reply

What was built, the choices made and why, evidence, open decisions.
