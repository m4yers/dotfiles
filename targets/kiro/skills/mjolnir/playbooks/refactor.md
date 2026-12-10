---
name: refactor
when: change structure without changing behaviour
route: playbook
principles: [minimize-reader-load, subtract-before-you-add, laziness-protocol, no-reinvent, prove-it-works, no-gaming]
---

# Refactor

Change structure without changing behaviour. A discovered bug or missing
feature is split out and rerouted.

## Steps

1. Pin current behaviour with a characterization test, snapshot, or
   equivalence script before moving anything (type check and lint are not a
   pin).
2. Name the target shape: module layout, types, call graph.
3. Delete dead code and collapse one-caller wrappers first.
4. Move in small steps that keep the pin green.
5. Migrate every caller and delete the old API in the same wave, no shims,
   then grep for missed usages in strings and docs.
6. Prove behaviour is unchanged against the pin and the project's checks.
7. Revert if the diff does not lower reader load.
8. Commit subtraction, reshape, and cleanup as separate commits when in a
   git repo, without pushing.

## Reply

The structure changed, the pin used, the equivalence proof, and what was
reverted.
