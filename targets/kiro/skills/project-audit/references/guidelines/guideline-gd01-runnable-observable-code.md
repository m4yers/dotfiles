# GD01 Runnable, observable code

**Statement.** Give agents runnable, observable code: reusable, tested CLIs for
building, running, seeding, and inspecting the system, with structured output.

**Why it helps agents.** An agent that can run the system and read its output
verifies its own work instead of guessing.

## Evidence signals

- `cli_entrypoints` in `surface.json` (scripts/, bin/, Makefile targets, package
  scripts, pyproject scripts) and overview `fallback_build_cmd` /
  `fallback_test_cmd`.
- One-off scripts without tests; scripts that print unstructured logs only.
- Instruction-file rules describing multi-step manual command sequences.
- `surface.json` `skill_files[]` (repo skills under `.kiro/skills`,
  `.claude/skills`, `.cursor/skills`, plugin dirs): a skill with many
  `inline_command_blocks` and `script_count == 0` holds inline recipes that
  should be a script; `duplicate_script_names` across skills signal ad hoc
  scripts that should be one shared skill script.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `cli_entrypoints`: entrypoints found (scripts/, bin/, Makefile targets,
  package and pyproject scripts).
- `cli_verbs_covered`: how many of build, test, run, inspect have an entrypoint
  whose name contains the verb (`inspect` also matches `status`, `show`,
  `dump`).
- `tested_cli_share`: entrypoints whose name appears in a test file, divided by
  `max(cli_entrypoints, 1)`.
- `structured_output_share`: script entrypoints that emit JSON (`json.dump`,
  `--json`, `JSON.stringify`, `jq`), divided by `max(script entrypoints, 1)`.
- `recipe_skill_share`: repo skills with 3 or more inline command blocks and no
  scripts, divided by `max(skills, 1)`.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - cli_entrypoints >= 1
2:
  - cli_verbs_covered >= 3
  - tested_cli_share >= 0.30
  - recipe_skill_share <= 0.50
3:
  - cli_verbs_covered == 4
  - tested_cli_share >= 0.80
  - structured_output_share >= 0.50
  - recipe_skill_share == 0
```

## Fix ladder

Stop at the first rung that enforces GD01; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Build one CLI with named subcommands for build, run,
   seed, and inspect that emits JSON or another structured format.
2. Lint or dependency rule: Not applicable.
3. Test or check: Test each CLI subcommand and its output format.
4. CLI or directory structure: Replace multi-step manual sequences in
   instruction files with CLI subcommands; move skill steps with many inline
   command blocks and no scripts into scripts; merge scripts duplicated across
   skills into one shared script.
5. AGENTS.md prose: When to use which CLI if the choice needs judgment. Skills
   keep workflow and judgment, not implementation detail.
