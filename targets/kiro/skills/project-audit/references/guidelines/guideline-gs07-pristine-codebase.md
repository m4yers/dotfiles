# GS07 Pristine codebase

**Statement.** Keep the codebase free of the patterns agents should not copy.
Banning an anti-pattern means linting new uses and removing the old ones.

**Why it helps agents.** Agents imitate what they read. One surviving example of
a banned pattern is a template for the next hundred.

## Evidence signals

- Banned patterns named in instruction files or lint configs that still occur in
  code (grep for them).
- Lint suppressions (`noqa`, `eslint-disable`, `#[allow(`, `nolint`,
  `@SuppressWarnings`) and their counts.
- Baseline or allowlist files that grandfather violations.
- Dead code, duplicated helpers, two ways to do one thing.
- `surface.json` `largest_files[]` (top 20 source files by line count): files
  over ~1000 lines are god-file candidates that agents extend instead of
  splitting.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `lint_configs`: lint config files found.
- `suppressions_per_kloc`: lint suppressions (`noqa`, `eslint-disable`,
  `#[allow(`, `nolint`, `NOLINT`, `@SuppressWarnings`, `type: ignore`,
  `rubocop:disable`) per 1000 code lines.
- `baseline_entries`: non-empty lines in baseline or allowlist files that
  grandfather lint violations.
- `god_file_share`: source files over 1000 lines divided by source files.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - lint_configs >= 1
2:
  - suppressions_per_kloc <= 2.0
  - god_file_share <= 0.02
3:
  - suppressions_per_kloc <= 0.5
  - baseline_entries == 0
  - god_file_share == 0
```

## Fix ladder

Stop at the first rung that enforces GS07; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Delete dead code and duplicated helpers so one way
   remains; split each god file (over ~1000 lines) by feature.
2. Lint or dependency rule: Enable the banned-pattern rule repository-wide, fail
   CI on new suppressions, and shrink baselines and allowlists to zero. List
   every existing violation in `fix.cleanup`.
3. Test or check: Add a CI check that fails when the suppression or baseline
   count grows.
4. CLI or directory structure: Give each split god file one directory per
   feature (GS01).
5. AGENTS.md prose: Nothing; a ban in prose alone is a GS07 finding.
