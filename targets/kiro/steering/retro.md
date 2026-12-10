# Retro

Track learnings worth encoding into code, skills, steering, or prompts. Default
stance: when the user asks for a fix, fix it. Do not preempt with a retro.

## When to write

Write a retro only when the lesson should outlive this session.

**Write when:**

- User corrects your behavior, defaults, or process — the lesson is
  behavioral and outlives any specific fix.
- User surfaces a factual error or wrong mental model you can't "fix in
  code" this turn.
- You discover a missing safety net, automated check, or process gap. Retro
  the gap, not the bug that exposed it.
- You discover a workflow pattern, skill improvement, or steering rule worth
  encoding for future sessions.
- You self-correct a tool-usage mistake whose root cause is a missing rule.
  Retro the rule, not the mistake.

**Do NOT write when:**

- User asked for a fix and you applied it this session.
- You found and fixed a bug mid-task without changing your understanding.
- The "lesson" is the specific bug or typo with no durable rule behind it.
- Routine task completion, things already in skills/steering, or transient
  details (ticket IDs, cluster names).

When in doubt, finish the request first. Decide at the end, when the
durability of the lesson is clear.

If the issue is fixed in the same session, delete its item as the fix now
rule below says (`retro-table.py --decision applied`).

## Propose and queue

When a lesson qualifies, first look for a code or environment fix that
removes the issue next time: a lint rule, type, script, check, or directory
rule. Fall back to skill/steering/prompt prose only when no check can
enforce it, and say why in Why code. Write the item right away per How to
write, then end the response with:

```
---
### 🌱 Retro proposal
| Field         | Value                                      |
| ------------- | ------------------------------------------ |
| Learning      | <durable rule, one line>                   |
| Target        | `<area> · <target>`                        |
| Why code      | <why a check enforces it, or why it can't> |
| Proposed fix  | <concrete diff or description>             |

**→ fix now?** (otherwise it stays queued for retro)

<count line: last stdout line of write-retro-item.py>
---
```

- **fix now**: apply the fix in this session. Code target: edit
  `<project root>/<target>`, then run the lint/test commands from that
  project's AGENTS.md or README; ask the user only when none exist. Prose
  target: follow the `retro` skill's Apply Rules, including autochecks
  for skills and `LINT_WIDTH` for steering and prompts. Then run
  `python3 ~/.kiro/skills/home/retro/scripts/retro-table.py --delete <key>
  --decision applied`, where `<key>` is the file stem of the path
  write-retro-item.py printed; add `--force-deferred` when the item
  targets the retro skill itself.
- No answer or any other reply: the item stays pending for a later `retro`
  run. One prompt per lesson; do not ask again.

## How to write

Use the writer script:

```bash
python3 ~/.kiro/skills/home/retro/scripts/write-retro-item.py \
  --dir ~/.kiro/retro/pending/ \
  --area <code|skill|steering|prompt> \
  --action <new|update> \
  --severity <high|medium|low> \
  --title "<title>" --detail "<detail>" \
  --evidence "<evidence>" [--target <name>]
```

No `--session` flag: the writer reads `$KIRO_SESSION_ID` and fails if it
is unset. For code, pass `--target <path relative to the project root>`
(e.g. `targets/kiro/skills/vault/scripts/x.sh`); the writer records the
project root on every item.

Pick `area` by routing to where the rule belongs:

0. A check, script, lint or type can enforce it → `code/update` or
   `code/new`, target = path relative to the project root
1. Existing skill covers it → `skill/update`, target = skill name
2. Existing steering file covers it → `steering/update`, target = file
3. Neither → `skill/new` or `steering/new`

End the response with the count line:

```
🌱 retro: N pending · K this session
```

Omit ` · K this session` when K = 0, and the line when N = 0. Take it from
write-retro-item.py's output or
`python3 ~/.kiro/skills/home/retro/scripts/retro_status.py`.

Once queued, do NOT implement the change unless the user says fix now.
