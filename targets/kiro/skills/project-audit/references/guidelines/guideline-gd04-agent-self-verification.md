# GD04 Agent self-verification

**Statement.** An agent can run each app like a user, observe the result, and
score it.

**Why it helps agents.** An agent that can drive the app and read a score checks
its own change end to end instead of stopping at "tests pass".

## Evidence signals

- `surface.json` `self_verification_tools[]` (playwright, cypress, puppeteer,
  selenium, CDP, simulators, pytest-benchmark, criterion, hyperfine, profilers
  and tracers).
- `skill_files[]` entries named verify or verification.
- Benchmark scripts that emit JSON output.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `self_verification_tools`: browser drivers, simulators, benchmark tools, and
  profilers in dependencies.
- `verification_entries`: CLI entrypoints or repo skills named `verify`,
  `smoke`, `e2e`, `bench`, or `perf`.
- `structured_verification_entries`: those that emit JSON.
- `app_coverage`: `verification_entries` divided by `max(apps, 1)`, capped at
  1.0; apps are the overview entrypoints.
- `benchmark_json`: 1 when a benchmark entry emits JSON, else 0.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - verification_entries >= 1
2:
  - structured_verification_entries >= 1
3:
  - app_coverage == 1.0
  - benchmark_json == 1
```

## Fix ladder

Stop at the first rung that enforces GD04; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Not applicable.
2. Lint or dependency rule: Not applicable.
3. Test or check: Add a scored metric (benchmark JSON with a threshold) for
   performance-sensitive paths, run in CI.
4. CLI or directory structure: Add one verification CLI or skill per app that
   starts it, exercises a user flow (browser driver, simulator, CDP), and emits
   structured results.
5. AGENTS.md prose: Which flows matter most.
