# GS03 Feature map

**Statement.** Keep a feature map: a maintained list of the system's features,
the names used for them, and where each lives in the code. Keep the intent
behind it written down too: principles, non-goals, roadmap, deprecations, and
success metrics.

**Why it helps agents.** Shared vocabulary lets an agent map a user's words to
the right code without searching the whole tree. Written intent lets a review
agent judge a change against product goals and planned deprecations.

## Evidence signals

- `feature_map_paths` in `surface.json`; architecture or features docs.
- Domains from the overview with no mapping to directories.
- The same concept named differently across directories.
- `surface.json` `intent_doc_paths[]` (principles, non-goals, roadmap,
  deprecation plans, KPIs, PRDs, ADRs) and their `referenced_from` (instruction
  files that link them); an intent doc no instruction file links is invisible to
  agents.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `feature_maps`: feature map files found.
- `map_path_exist_share`: paths listed in feature maps that exist, divided by
  `max(listed paths, 1)`.
- `map_dir_coverage`: top-level source dirs a feature map names, divided by
  `max(source_dirs, 1)`.
- `map_checked`: 1 when a CI command or test references a feature map file, else
  0\.
- `intent_linked_share`: intent docs linked from an instruction file, divided by
  intent docs; 0 when there are none.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - feature_maps >= 1
2:
  - map_path_exist_share == 1.0
  - map_dir_coverage >= 0.60
3:
  - map_dir_coverage >= 0.90
  - map_checked == 1
  - intent_linked_share == 1.0
```

## Fix ladder

Stop at the first rung that enforces GS03; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Rename the places where one concept carries different
   names so the map uses one term.
2. Lint or dependency rule: Not applicable.
3. Test or check: Add a check that every path in the feature map exists, every
   top-level feature directory is listed, and AGENTS.md links each intent doc.
4. CLI or directory structure: Add a feature map file (feature name, owning
   paths, entrypoints) and an intent doc (principles, non-goals, roadmap,
   deprecations, success metrics) linked from AGENTS.md.
5. AGENTS.md prose: Feature descriptions, the vocabulary itself, and the intent
   docs' content.
