# Agent-Ready Codebase Guidelines

The rule set project-audit judges a repository against, one file per guideline
under `guidelines/`. Each file holds evidence signals, exact metric definitions,
an adherence scale, and a fix ladder. `score-guidelines` computes the metrics
and the 0-3 score; auditors explain that score and cite `path:line` for every
finding, and do not score.

## Contents

- [Guidelines](#guidelines)
- [Blocks and scopes](#blocks-and-scopes)
- [Adherence scale format](#adherence-scale-format)
- [Trust ladder](#trust-ladder)

## Guidelines

Static (GS): read the code outside-in without running it. Dynamic (GD): run the
project, its tooling and its oracles.

### Static

- [GS01 Structure encodes context](guidelines/guideline-gs01-structure-encodes-context.md)
- [GS02 Risk zones are explicit](guidelines/guideline-gs02-risk-zones-are-explicit.md)
- [GS03 Feature map](guidelines/guideline-gs03-feature-map.md)
- [GS04 Corrections become code](guidelines/guideline-gs04-corrections-become-code.md)
- [GS05 Ban nuance-heavy APIs](guidelines/guideline-gs05-ban-nuance-heavy-apis.md)
- [GS06 Lint messages name the fix](guidelines/guideline-gs06-lint-messages-name-the-fix.md)
- [GS07 Pristine codebase](guidelines/guideline-gs07-pristine-codebase.md)
- [GS08 Ban most comments](guidelines/guideline-gs08-ban-most-comments.md)

### Dynamic

- [GD01 Runnable, observable code](guidelines/guideline-gd01-runnable-observable-code.md)
- [GD02 Inner loop first](guidelines/guideline-gd02-inner-loop-first.md)
- [GD03 Layered verification](guidelines/guideline-gd03-layered-verification.md)
- [GD04 Agent self-verification](guidelines/guideline-gd04-agent-self-verification.md)
- [GD05 Review verification artifacts](guidelines/guideline-gd05-review-verification-artifacts.md)

## Blocks and scopes

- The id prefix is the block: GS static, GD dynamic.
- Every static finding sets `scope`, the outermost level the fix acts on:
  `project` (partitioning, isolation, pieces intersecting), `package`
  (packages/folders), `file`, `function`, `block` (code blocks and comments),
  `line`.
- AGENTS.md issues are static `project` findings whatever guideline raised
  them.
- Dynamic findings set `scope: ""`.
- `findings-merge` orders static findings by scope in that order, then dynamic
  findings; severity then id break ties.

## Adherence scale format

A fenced `yaml` block under `## Adherence scale`, keys `1` to `3`, each a list
of `<metric> <op> <number>` conditions with `<`, `<=`, `==`, `>=`, or `>`. A
level holds when its conditions and every lower level's hold; the score is the
highest level that holds, 0 otherwise. Every metric a scale names is defined
under `## Metrics` as a `` `name` `` bullet and computed by `score-guidelines`,
which fails on any mismatch.

Findings tie to one metric. `findings-merge` sets severity from the lowest level
whose condition on that metric fails: level 1 high, 2 medium, 3 low, low when
none fails. A finding no metric measures (`metric: ""`) is high.

The report shows only the score; metrics and failed conditions stay in
`scores.json`.

## Trust ladder

The report maps adherence scores to the autonomy an agent can safely get. Each
level needs every minimum below it as well; report-render picks the highest
level whose minima all hold.

1. Read-only: the default; no minimum.
2. Act on tasks: GD01, GD02, GD04 >= 2.
3. Own an outcome: additionally GS04, GD03, GD05 >= 2.
4. Merge own PRs: additionally GD02, GD04 >= 3 and GS02 >= 2.

Merge autonomy applies only outside GS02 one-way paths; those keep a human
reviewer at every level.
