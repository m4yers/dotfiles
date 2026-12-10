# Agent-Ready Codebase Guidelines

The rule set project-audit judges a repository against, one file per guideline
under `guidelines/`. Each file holds evidence signals, exact metric definitions,
an adherence scale, and a fix ladder. `score-guidelines` computes the metrics
and the 0-3 score; auditors explain that score and cite `path:line` for every
finding, and do not score.

## Contents

- [Guidelines](#guidelines)
- [Adherence scale format](#adherence-scale-format)
- [Trust ladder](#trust-ladder)

## Guidelines

- [G01 Corrections become code](guidelines/guideline-01-corrections-become-code.md)
- [G02 Pristine codebase](guidelines/guideline-02-pristine-codebase.md)
- [G03 Ban nuance-heavy APIs](guidelines/guideline-03-ban-nuance-heavy-apis.md)
- [G04 Structure encodes context](guidelines/guideline-04-structure-encodes-context.md)
- [G05 Ban most comments](guidelines/guideline-05-ban-most-comments.md)
- [G06 Lint messages name the fix](guidelines/guideline-06-lint-messages-name-the-fix.md)
- [G07 Runnable, observable code](guidelines/guideline-07-runnable-observable-code.md)
- [G08 Feature map](guidelines/guideline-08-feature-map.md)
- [G09 Layered verification](guidelines/guideline-09-layered-verification.md)
- [G10 Review verification artifacts](guidelines/guideline-10-review-verification-artifacts.md)
- [G11 Inner loop first](guidelines/guideline-11-inner-loop-first.md)
- [G12 Agent self-verification](guidelines/guideline-12-agent-self-verification.md)
- [G13 Risk zones are explicit](guidelines/guideline-13-risk-zones-are-explicit.md)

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

## Trust ladder

The report maps adherence scores to the autonomy an agent can safely get. Each
level needs every minimum below it as well; report-render picks the highest
level whose minima all hold.

1. Read-only: the default; no minimum.
2. Act on tasks: G07, G11, G12 >= 2.
3. Own an outcome: additionally G01, G09, G10 >= 2.
4. Merge own PRs: additionally G11, G12 >= 3 and G13 >= 2.

Merge autonomy applies only outside G13 one-way paths; those keep a human
reviewer at every level.
