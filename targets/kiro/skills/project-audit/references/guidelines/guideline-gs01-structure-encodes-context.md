# GS01 Structure encodes context

**Statement.** Directory structure encodes context: layers, domains, and
ownership are visible in paths, and dependency rules between layers are
enforced.

**Why it helps agents.** A path tells an agent what a file may import and where
new code goes, without reading prose.

## Evidence signals

- Overview `top_dirs` and `entrypoints`; whether layers or domains map to
  directories.
- `dep_rule_configs` in `surface.json`; their absence with a layered layout.
- Imports that cross layers in the wrong direction (grep imports in lower layers
  for upper-layer modules).
- Catch-all directories (`utils`, `misc`, `common`) with mixed concerns.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `source_dirs`: top-level directories holding source files.
- `dep_rule_configs`: dependency-rule config files found.
- `uncovered_dir_share`: source dirs no dependency-rule config names, divided by
  `max(source_dirs, 1)`.
- `catch_all_file_share`: source files under directories named `utils`, `util`,
  `misc`, `common`, `helpers`, or `shared`, divided by source files.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - source_dirs >= 2
  - catch_all_file_share <= 0.20
2:
  - dep_rule_configs >= 1
  - catch_all_file_share <= 0.10
3:
  - uncovered_dir_share == 0
  - catch_all_file_share <= 0.05
```

## Fix ladder

Stop at the first rung that enforces GS01; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Use module or crate visibility (package-private,
   `pub(crate)`, `internal`) to hide a layer's internals from the layers above
   it.
2. Lint or dependency rule: Add a dependency rule (import-linter,
   dependency-cruiser, ArchUnit, deptrac) that encodes the allowed direction.
   List every wrong-direction import in `fix.cleanup`.
3. Test or check: Where no dependency tool fits the language, add an
   architecture test that fails on a new wrong-direction import.
4. CLI or directory structure: Move misplaced files; split catch-all directories
   (`utils`, `misc`, `common`) by concern.
5. AGENTS.md prose: Per-directory AGENTS.md for the judgment a layer owns: what
   belongs here and what does not.
