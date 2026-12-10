# GS04 Corrections become code

**Statement.** Every correction an agent needs more than once becomes code, an
API change, or a deterministic check before it becomes prose.

**Why it helps agents.** An agent rereads prose each session and may still miss
it; a failing check corrects it every time without context cost.

## Evidence signals

- `surface.json` `instruction_files[].rules`: rules phrased as "always",
  "never", "do not", "must" that a linter, type, or test could enforce.
- Rules that duplicate an existing lint config or CI command (`lint_configs`,
  `ci_files[].commands`).
- Repeated review-style corrections in instruction files with no matching check.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `instruction_rules`: rule lines across instruction files.
- `enforceable_rules`: rules matching `always`, `never`, `must`, `do not`,
  `don't`, `avoid`, or `only use` (case-insensitive).
- `unbacked_enforceable_share`: enforceable rules naming no existing check (no
  backticked workspace path that exists, no lint rule id from a lint config, no
  CI command or CLI entrypoint name), divided by `max(enforceable_rules, 1)`.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - unbacked_enforceable_share <= 0.75
2:
  - unbacked_enforceable_share <= 0.40
3:
  - unbacked_enforceable_share <= 0.10
```

## Fix ladder

Stop at the first rung that enforces GS04; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Replace a rule about how to call something with a type,
   wrapper, or narrowed signature so the wrong call does not compile.
2. Lint or dependency rule: Turn "never use or import X" rules into lint or
   restricted-import rules; delete rules that duplicate an existing lint config.
3. Test or check: Turn "always do Y" behaviour rules into a test or CI check.
4. CLI or directory structure: Turn "run A, then B" rules into one command and
   point the rule at it.
5. AGENTS.md prose: Judgment calls only: trade-offs, naming taste, when to ask
   the user. When a rule moves to a check, delete it and leave a one-line
   pointer to the check.
