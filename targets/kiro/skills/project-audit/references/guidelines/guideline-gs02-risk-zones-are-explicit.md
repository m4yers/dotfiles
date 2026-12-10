# GS02 Risk zones are explicit

**Statement.** One-way-door paths (data loss, migrations, infra, deploy,
databases) are listed and gated; two-way-door paths are open to autonomous merge
and sampled afterwards.

**Why it helps agents.** An agent can move fast where mistakes are cheap to undo
only when the expensive places are named and enforced.

## Evidence signals

- `surface.json` `risk_zone_paths[]` (CODEOWNERS, `migrations/`, `deploy/`,
  `infra/`, `terraform/`, `cdk/`, `k8s/`, `helm/`).
- Protected-path rules in repository or CI config.
- Whether `ci_files[].commands` treat those paths differently.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `risk_zones`: one-way-door paths from `risk_zone_paths`, CODEOWNERS files
  excluded.
- `listed_share`: risk zones matched by a CODEOWNERS or protected-path pattern,
  divided by risk zones; 1.0 when there are none.
- `gated_share`: risk zones named by a CI path filter or approval rule
  (`paths:`, `rules: changes:`, `environment:` with reviewers), divided by risk
  zones; 1.0 when there are none.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - listed_share > 0
2:
  - listed_share >= 0.80
3:
  - listed_share == 1.0
  - gated_share == 1.0
```

## Fix ladder

Stop at the first rung that enforces GS02; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Not applicable.
2. Lint or dependency rule: Add CODEOWNERS or a protected-path list covering the
   one-way areas (migrations, deploy, infra, databases).
3. Test or check: Add a CI check that requires human approval when a PR touches
   a listed path.
4. CLI or directory structure: Keep one-way code under named directories
   (`migrations/`, `deploy/`, `infra/`) so the path list stays short.
5. AGENTS.md prose: Why an area is one-way, when its path does not say so.
