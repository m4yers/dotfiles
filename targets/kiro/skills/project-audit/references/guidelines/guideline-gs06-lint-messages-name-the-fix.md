# GS06 Lint messages name the fix

**Statement.** Every custom lint or check error message names the root-cause
fix, not just the violation.

**Why it helps agents.** An agent fixes what the message tells it to. A message
that only says "forbidden" invites a suppression or a workaround.

## Evidence signals

- Custom lint rules, check scripts, and their message strings (grep the rule
  definitions and CI scripts in `ci_files`).
- Messages that state a violation without the replacement API, file, or command.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `custom_checks`: repo check scripts (under `scripts/`, `tools/`, `lint/`, or
  invoked by a CI command) that print an error and exit non-zero.
- `fix_named_share`: their error messages that name a fix (`use `, `run `,
  `instead`, `replace`, `move to`, or a backticked path or command), divided by
  `max(messages, 1)`.
- `tested_check_share`: custom checks whose message text appears in a test file,
  divided by `max(custom_checks, 1)`.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - custom_checks >= 1
  - fix_named_share >= 0.25
2:
  - fix_named_share >= 0.75
3:
  - fix_named_share >= 0.95
  - tested_check_share >= 0.80
```

## Fix ladder

Stop at the first rung that enforces GS06; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Route custom checks through one reporting helper that
   requires a fix field, so a check cannot report a bare violation.
2. Lint or dependency rule: Rewrite each custom lint message to name the
   replacement: use `X` from `path`, or run `command`.
3. Test or check: Add a test per custom rule that asserts its message names the
   fix.
4. CLI or directory structure: Have check scripts print the command that fixes
   the violation (a formatter, a codemod).
5. AGENTS.md prose: Nothing; the message is the documentation.
