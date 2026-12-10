# GS08 Ban most comments

**Statement.** Ban most comments, especially ones justifying workarounds. Code,
names, types, and tests carry intent; a workaround gets fixed or gets a tracked
issue, not a paragraph.

**Why it helps agents.** Comments drift from code and agents trust them.
Workaround comments teach agents to add more workarounds.

## Evidence signals

- `comment_stats` in `surface.json`: comment-to-code ratio per language.
- `comment_stats.markers`: TODO, FIXME, HACK, XXX, "workaround" with
  `path:line`.
- Commented-out code; comments restating the next line.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `comment_ratio`: comment lines divided by code lines.
- `untracked_markers_per_kloc`: TODO, FIXME, HACK, XXX, or "workaround" markers
  with no issue id (`ABC-123`, `#123`, or a URL on the same line) per 1000 code
  lines.
- `commented_out_lines_per_kloc`: comment lines whose body parses as code (ends
  in `;`, `{`, `}`, or `)`, or starts with a language keyword) per 1000 code
  lines.
- `marker_check`: 1 when a lint config enables a marker or commented-out code
  rule (ruff `ERA`/`FIX`/`TD`, pylint `fixme`, eslint `no-warning-comments`,
  golangci `godox`), else 0.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - comment_ratio <= 0.25
  - untracked_markers_per_kloc <= 2.0
2:
  - comment_ratio <= 0.15
  - untracked_markers_per_kloc <= 0.5
  - marker_check == 1
3:
  - comment_ratio <= 0.10
  - untracked_markers_per_kloc == 0
  - commented_out_lines_per_kloc == 0
```

## Fix ladder

Stop at the first rung that enforces GS08; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Fix each workaround, or replace the comment with a name,
   type, or test that carries the intent; then delete the comment. A workaround
   that cannot be fixed now gets a tracked issue (`fix.kind: process`) and loses
   its justification.
2. Lint or dependency rule: Lint against commented-out code and against TODO,
   FIXME, HACK, or XXX markers without an issue id. List every existing marker
   in `fix.cleanup`.
3. Test or check: Where the linter has no such rule, add a CI step that fails on
   an untracked marker.
4. CLI or directory structure: Not applicable.
5. AGENTS.md prose: A comment explaining a non-obvious external constraint (a
   protocol quirk, a magic value's origin) at the line that needs it.
