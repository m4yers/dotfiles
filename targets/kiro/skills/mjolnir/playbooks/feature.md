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
3. Name the data shape and the module boundary before writing logic. At
   every fork with a viable alternative here or in step 5, pick one per
   principle-commit-and-move and log it with `$MJOLNIR_PLAN decide --title
   'Why not X?' --alt '<option>' --impact <1-3> --files <paths>`; impact 3
   means an override would change the most.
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
   (push is an operator stop). Each commit message ends with a
   `Decisions: D2 D5` trailer naming the decisions it implements.

## Reply

What was built and evidence, then the output of `$MJOLNIR_PLAN decisions
--report` verbatim. After an override round, open with one line on how the
operator's reply was read and which decisions stay open, and report with
`--after <first override id>` so only new or changed decisions show.

## Override

An operator reply such as `D3b` or `D3: <text>` is a steer: run
`$MJOLNIR_PLAN override D3 --to b` (or `--to '<text>'`) per decision named,
then continue Execute on the rework steps it appends.
