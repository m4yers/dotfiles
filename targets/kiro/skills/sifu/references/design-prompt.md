# Design Guidance: prompt

What `design-author` populates for a `prompt` skill. Rules live in
`prompt-conventions.md`.

- `sections` — one entry: the `# <Title>` H1 with prose paragraphs telling
  the agent the task, what to produce, and the quality bar. No other
  sections, no Completion.
- `files` — empty; SKILL.md is the only file.
- `tasks` — empty.
- `behaviour` — what the agent produces, in one line.
- `decisions` — at most 3: why a prompt and not a flow, the trigger phrases.
