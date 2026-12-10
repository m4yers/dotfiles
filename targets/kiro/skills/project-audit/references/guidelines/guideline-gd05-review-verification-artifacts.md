# GD05 Review verification artifacts

**Statement.** Review verification artifacts (test results, property
counterexamples, screenshots, traces, benchmark output) instead of reading diffs
line by line.

**Why it helps agents.** When CI produces artifacts that show behaviour, a
reviewer checks outcomes and agents get a clear acceptance bar.

## Evidence signals

- `ci_files[].commands`: whether CI publishes test reports, coverage,
  screenshots, or traces.
- PR or review templates and contribution docs that ask for evidence.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `ci_test_commands`: CI commands that run the test system or a test entrypoint.
- `artifact_steps`: CI lines publishing artifacts (`upload-artifact`,
  `artifacts:`, `reports:`, `--junitxml`, `junit`, coverage report uploads).
- `artifact_required`: 1 when a CI step fails on a missing artifact
  (`if-no-files-found: error`, or a check on the report file), else 0.
- `pr_template_evidence`: 1 when a PR or MR template asks for test results,
  screenshots, traces, or benchmarks, else 0.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - ci_test_commands >= 1
2:
  - artifact_steps >= 1
3:
  - artifact_required == 1
  - pr_template_evidence == 1
```

## Fix ladder

Stop at the first rung that enforces GD05; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Not applicable.
2. Lint or dependency rule: Not applicable.
3. Test or check: Fail CI when an expected artifact (test report, coverage,
   screenshot, trace, benchmark output) is missing.
4. CLI or directory structure: Make CI publish the artifacts; add a PR template
   section that links them.
5. AGENTS.md prose: What a reviewer should look for in each artifact.
