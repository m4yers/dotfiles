# Design Guidance: tool

What `design-author` populates for a `tool` skill. Rules live in
`tool-conventions.md`.

- `sections` — typically one numbered Steps section.
- `files` — `scripts/*` (shim plus helpers) and any reference files.
- `cli_surface` — the main shim's subcommands, when it has any.
- `tasks` — empty.
- `cli_surface` — the commands the steps call, when a shim backs them.
- `flow` — operator → steps → what they produce, at most 5 hops.
- `behaviour` — inputs, outputs, failure handling.
- `decisions` — at most 5: script layout, error handling, alternatives
  rejected.
