---
name: refactor
when: change structure without changing behaviour
route: playbook
---

# Refactor

Change structure without changing behaviour. A discovered bug or missing
feature is split out and rerouted.

## Steps

1. Pin current behaviour with a characterization test, snapshot, or
   equivalence script before moving anything (type check and lint are not a
   pin). Use skills: `principle-test-behavior-not-implementation`,
   `principle-prove-it-works`.
2. Name the target shape: module layout, types, call graph. Use skills:
   `principle-minimize-reader-load`, `principle-no-reinvent`.
3. Delete dead code and collapse one-caller wrappers first. Use skills:
   `principle-subtract-before-you-add`.
4. Move in small steps that keep the pin green.
5. Migrate every caller and delete the old API in the same wave, no shims,
   then grep for missed usages in strings and docs. Use skills:
   `principle-laziness-protocol`.
6. Prove behaviour is unchanged against the pin and the project's checks.
   Use skills: `principle-prove-it-works`, `principle-no-gaming`.
7. Revert if the diff does not lower reader load. Use skills:
   `principle-minimize-reader-load`.
8. Commit subtraction, reshape, and cleanup as separate commits when in a
   git repo, without pushing.

## Reply

The structure changed, the pin used, the equivalence proof, and what was
reverted.
