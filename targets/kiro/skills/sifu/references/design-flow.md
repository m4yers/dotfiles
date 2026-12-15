# Design Guidance: flow

What `design-author` populates for a `flow` skill. Rules live in
`flow-conventions.md`.

- `sections` — `Invariants` (rules that hold across every adaptation),
  `Workflow` (one entry per `### Step N`: goal, default sub-steps, where
  the operator may redirect). Parameters, Aliases, and Completion come
  from `templates/skill/flow.md.j2`; a flow has no `Rules` section.
- `files` — `scripts/*` for every deterministic operation the steps call,
  plus reference files for content needed only in some steps.
- `tasks` — empty.
- `flow` — the steps as hops (operator → step → artifact), at most 5.
- `behaviour` — the invariants and where the operator steers.
- `decisions` — at most 5: why `flow` over `workflow`, where state lives,
  which operations are scripted.
