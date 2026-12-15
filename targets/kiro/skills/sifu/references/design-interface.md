# Design Guidance: interface

What `design-author` populates for an `interface` skill. Rules live in
`interface-conventions.md`.

- `sections` — the sections interface-conventions requires (Invocation,
  API, Commands, branches).
- `files` — one reference file per branch, plus example pages.
- `tasks` — empty.
- `cli_surface` — one entry per command: `command`, `args`, one-line
  `description`.
- `flow` — caller → script → what it touches, with what crosses each hop.
- `behaviour` — state model, error and exit contract, invariants.
- `decisions` — at most 5: surface area, branching strategy, alternatives
  rejected.
