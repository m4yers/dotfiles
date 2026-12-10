# GS05 Ban nuance-heavy APIs

**Statement.** Ban APIs that need nuance to use well (raw SQL strings, manual
locking, raw threads, unchecked casts, direct HTTP clients, time and randomness
without injection) everywhere outside a framework layer that wraps them.

**Why it helps agents.** Agents use an API the way the nearest example does. A
narrow, safe wrapper removes the nuance they would otherwise get wrong.

## Evidence signals

- Direct uses of low-level APIs across many modules (grep imports and call
  sites).
- An existing wrapper module that is bypassed.
- Instruction-file rules explaining how to use such an API correctly.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `raw_api_file_share`: source files with at least one call to a per-language
  nuance-heavy API token (raw SQL execute, raw threads, manual locks, direct
  HTTP clients, wall clock, unseeded randomness; token table in
  `scan-agent-surface`), divided by source files.
- `raw_api_dirs`: distinct top-level directories holding those calls.
- `restricted_import_rules`: banned-API or restricted-import entries in lint or
  dependency configs (`no-restricted-imports`, `banned-api`, `depguard`,
  import-linter `forbidden` contracts).

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - raw_api_file_share <= 0.20
2:
  - raw_api_file_share <= 0.05
  - restricted_import_rules >= 1
3:
  - raw_api_dirs <= 1
  - restricted_import_rules >= 1
```

## Fix ladder

Stop at the first rung that enforces GS05; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Add or name the wrapper (query builder, lock helper, task
   pool, injected clock and RNG, typed HTTP client) and migrate call sites into
   it.
2. Lint or dependency rule: Ban the raw API outside the wrapper's directory with
   a restricted-import or banned-API rule. List every existing call site in
   `fix.cleanup`.
3. Test or check: Test the wrapper on the nuance it hides (escaping, lock order,
   timeouts, retries).
4. CLI or directory structure: Keep the wrapper in one framework-layer directory
   and name that directory in the rule.
5. AGENTS.md prose: When to extend the wrapper versus add a new one.
