# GD02 Inner loop first

**Statement.** Fix the inner loop (fast local build, test, lint, and run) before
automating the outer loop (agents opening PRs, background agents, CI bots).

**Why it helps agents.** An agent iterates as fast as the inner loop allows; a
slow or flaky loop multiplies across every automated run.

## Evidence signals

- Overview `build_system`, `test_system`, and fallback commands; whether one
  command runs the fast checks.
- CI-only checks with no local equivalent (`ci_files[].commands` versus
  `cli_entrypoints`).
- Instruction-file rules about waiting, retrying, or skipping slow steps.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `local_check_cmds`: entrypoints named `check`, `ci`, `verify`, `test`, or
  `lint`, plus the overview fallback test command when set.
- `ci_local_parity`: CI commands (setup lines such as checkout and dependency
  install excluded) that invoke a CLI entrypoint or the fallback build or test
  command, divided by `max(CI commands, 1)`.
- `fast_target`: 1 when a fast entrypoint (`*-fast`, `quick`, `unit`,
  `test-unit`) exists next to a full test entrypoint, else 0.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - local_check_cmds >= 1
2:
  - ci_local_parity >= 0.50
3:
  - ci_local_parity >= 0.90
  - fast_target == 1
```

## Fix ladder

Stop at the first rung that enforces GD02; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Not applicable.
2. Lint or dependency rule: Not applicable.
3. Test or check: Make CI call the same local check command, so the two cannot
   drift.
4. CLI or directory structure: Add one fast local command that runs build, lint,
   and fast tests; put slow suites behind an explicit target.
5. AGENTS.md prose: When to run the slow suites.
