# Agent-Ready Codebase Guidelines

The rule set project-audit judges a repository against. Each guideline names
what to look for, the deterministic fixes that enforce it, what may stay as
AGENTS.md prose, and a 0-3 adherence rubric. Auditors cite `path:line` for
every claim.

## Contents

- [Fix ladder](#fix-ladder)
- [Adherence scale](#adherence-scale)
- [G01 Corrections become code](#g01-corrections-become-code)
- [G02 Pristine codebase](#g02-pristine-codebase)
- [G03 Ban nuance-heavy APIs](#g03-ban-nuance-heavy-apis)
- [G04 Structure encodes context](#g04-structure-encodes-context)
- [G05 Ban most comments](#g05-ban-most-comments)
- [G06 Lint messages name the fix](#g06-lint-messages-name-the-fix)
- [G07 Runnable, observable code](#g07-runnable-observable-code)
- [G08 Feature map](#g08-feature-map)
- [G09 Layered verification](#g09-layered-verification)
- [G10 Review verification artifacts](#g10-review-verification-artifacts)
- [G11 Inner loop first](#g11-inner-loop-first)
- [G12 Agent self-verification](#g12-agent-self-verification)
- [G13 Risk zones are explicit](#g13-risk-zones-are-explicit)
- [Trust ladder](#trust-ladder)

## Fix ladder

Every finding climbs this ladder and stops at the first rung that enforces
the guideline. Higher rungs fail loudly and cannot be skipped by an agent;
prose can.

1. Code or API change: make the wrong thing impossible to write (types,
   removed functions, narrower signatures, framework wrappers).
2. Lint rule or dependency rule: make the wrong thing fail the build.
3. Test or check: make the wrong behaviour fail CI.
4. CLI or directory structure: make the right thing the obvious path.
5. AGENTS.md prose: only for judgment no check can encode. State why in
   `no_check_reason`.

A ban is only complete when it lints new uses and removes the old ones:
list existing violations in `fix.cleanup`.

## Adherence scale

- 0: absent. No sign of the practice; violations are common.
- 1: partial. The practice exists in places but is unenforced or
  inconsistent.
- 2: mostly. Enforced for most of the codebase with known gaps.
- 3: full. Enforced by checks everywhere it applies; no findings needed.

## G01 Corrections become code

**Statement.** Every correction an agent needs more than once becomes code,
an API change, or a deterministic check before it becomes prose.

**Why it helps agents.** An agent rereads prose each session and may still
miss it; a failing check corrects it every time without context cost.

**Evidence signals.**
- `surface.json` `instruction_files[].rules`: rules phrased as "always",
  "never", "do not", "must" that a linter, type, or test could enforce.
- Rules that duplicate an existing lint config or CI command
  (`lint_configs`, `ci_files[].commands`).
- Repeated review-style corrections in instruction files with no matching
  check.

**Deterministic fixes.** Convert each enforceable rule into a lint rule,
type, wrapper API, or test; then delete the rule and leave a one-line pointer
to the check.

**What stays prose.** Judgment calls: trade-offs, naming taste, when to ask
the user.

**Rubric.** 0: most rules are enforceable but only written down. 1: a few
are backed by checks. 2: most enforceable rules have checks; some prose
duplicates remain. 3: instruction files hold only judgment rules.

## G02 Pristine codebase

**Statement.** Keep the codebase free of the patterns agents should not
copy. Banning an anti-pattern means linting new uses and removing the old
ones.

**Why it helps agents.** Agents imitate what they read. One surviving
example of a banned pattern is a template for the next hundred.

**Evidence signals.**
- Banned patterns named in instruction files or lint configs that still
  occur in code (grep for them).
- Lint suppressions (`noqa`, `eslint-disable`, `#[allow(`, `nolint`,
  `@SuppressWarnings`) and their counts.
- Baseline or allowlist files that grandfather violations.
- Dead code, duplicated helpers, two ways to do one thing.
- `surface.json` `largest_files[]` (top 20 source files by line count): files
  over ~1000 lines are god-file candidates that agents extend instead of
  splitting.

**Deterministic fixes.** Enable the lint rule repository-wide; remove the
existing violations listed in `fix.cleanup`; shrink baselines to zero; fail
CI on new suppressions. Split each god file by feature into one directory
per feature (G04).

**What stays prose.** Nothing for a ban; a ban in prose alone is a G02
finding.

**Rubric.** 0: bans exist only in prose, violations widespread. 1: lints
exist but large baselines or suppressions. 2: lints enforced, a few
violations remain. 3: no known violations, suppressions rare and justified
by the check itself.

## G03 Ban nuance-heavy APIs

**Statement.** Ban APIs that need nuance to use well (raw SQL strings,
manual locking, raw threads, unchecked casts, direct HTTP clients, time and
randomness without injection) everywhere outside a framework layer that
wraps them.

**Why it helps agents.** Agents use an API the way the nearest example does.
A narrow, safe wrapper removes the nuance they would otherwise get wrong.

**Evidence signals.**
- Direct uses of low-level APIs across many modules (grep imports and call
  sites).
- An existing wrapper module that is bypassed.
- Instruction-file rules explaining how to use such an API correctly.

**Deterministic fixes.** Add or name the wrapper; ban the raw API outside the
wrapper's directory with a lint or dependency rule (restricted imports,
banned-API lists); migrate existing call sites.

**What stays prose.** When to extend the wrapper versus add a new one.

**Rubric.** 0: raw APIs used everywhere. 1: wrapper exists but unenforced.
2: enforced with exceptions. 3: raw APIs reachable only from the framework
layer, enforced by a check.

## G04 Structure encodes context

**Statement.** Directory structure encodes context: layers, domains, and
ownership are visible in paths, and dependency rules between layers are
enforced.

**Why it helps agents.** A path tells an agent what a file may import and
where new code goes, without reading prose.

**Evidence signals.**
- Overview `top_dirs` and `entrypoints`; whether layers or domains map to
  directories.
- `dep_rule_configs` in `surface.json`; their absence with a layered layout.
- Imports that cross layers in the wrong direction (grep imports in lower
  layers for upper-layer modules).
- Catch-all directories (`utils`, `misc`, `common`) with mixed concerns.

**Deterministic fixes.** Add dependency rules (import-linter,
dependency-cruiser, ArchUnit, deptrac, crate or module visibility) that
encode the allowed direction; move misplaced files; split catch-all
directories.

**What stays prose.** Per-directory AGENTS.md for the judgment a layer owns
(what belongs here, what does not).

**Rubric.** 0: flat or arbitrary layout, no rules. 1: layered layout, no
enforced rules. 2: rules cover the main layers. 3: every layer boundary is
enforced and violations fail CI.

## G05 Ban most comments

**Statement.** Ban most comments, especially ones justifying workarounds.
Code, names, types, and tests carry intent; a workaround gets fixed or gets
a tracked issue, not a paragraph.

**Why it helps agents.** Comments drift from code and agents trust them.
Workaround comments teach agents to add more workarounds.

**Evidence signals.**
- `comment_stats` in `surface.json`: comment-to-code ratio per language.
- `comment_stats.markers`: TODO, FIXME, HACK, XXX, "workaround" with
  `path:line`.
- Commented-out code; comments restating the next line.

**Deterministic fixes.** Lint rules against commented-out code and untracked
TODO markers (require an issue id); remove restating comments; fix or ticket
each workaround and delete its justification.

**What stays prose.** Comments explaining a non-obvious external constraint
(a protocol quirk, a magic value's origin) at the line that needs it.

**Rubric.** 0: high ratio, many workaround markers. 1: some cleanup, no
check. 2: marker check exists, backlog remains. 3: few comments, every
marker tracked, enforced by a check.

## G06 Lint messages name the fix

**Statement.** Every custom lint or check error message names the root-cause
fix, not just the violation.

**Why it helps agents.** An agent fixes what the message tells it to. A
message that only says "forbidden" invites a suppression or a workaround.

**Evidence signals.**
- Custom lint rules, check scripts, and their message strings (grep the
  rule definitions and CI scripts in `ci_files`).
- Messages that state a violation without the replacement API, file, or
  command.

**Deterministic fixes.** Rewrite each message to name the replacement (use
`X` from `path`, run `command`); add a test asserting the message text for
custom rules.

**What stays prose.** Nothing; the message is the documentation.

**Rubric.** 0: no custom checks, or messages are bare. 1: some messages name
the fix. 2: most do. 3: every custom check names its fix and is tested.

## G07 Runnable, observable code

**Statement.** Give agents runnable, observable code: reusable, tested CLIs
for building, running, seeding, and inspecting the system, with structured
output.

**Why it helps agents.** An agent that can run the system and read its
output verifies its own work instead of guessing.

**Evidence signals.**
- `cli_entrypoints` in `surface.json` (scripts/, bin/, Makefile targets,
  package scripts, pyproject scripts) and overview `fallback_build_cmd` /
  `fallback_test_cmd`.
- One-off scripts without tests; scripts that print unstructured logs only.
- Instruction-file rules describing multi-step manual command sequences.
- `surface.json` `skill_files[]` (repo skills under `.kiro/skills`,
  `.claude/skills`, `.cursor/skills`, plugin dirs): a skill with many
  `inline_command_blocks` and `script_count == 0` holds inline recipes that
  should be a script; `duplicate_script_names` across skills signal ad hoc
  scripts that should be one shared skill script.

**Deterministic fixes.** Wrap repeated command sequences in one CLI with
named subcommands; add tests for the CLI; emit JSON or another structured
format; point instruction files at the CLI. Move deterministic skill steps
into scripts or CLIs and leave judgment and workflow in SKILL.md; skills
encode workflow, not implementation detail.

**What stays prose.** When to use which CLI if the choice needs judgment.

**Rubric.** 0: no entry commands beyond the build tool. 1: ad hoc scripts.
2: a CLI covers common tasks, partly tested. 3: tested CLIs cover build,
run, test, and inspection with structured output.

## G08 Feature map

**Statement.** Keep a feature map: a maintained list of the system's
features, the names used for them, and where each lives in the code. Keep
the intent behind it written down too: principles, non-goals, roadmap,
deprecations, and success metrics.

**Why it helps agents.** Shared vocabulary lets an agent map a user's words
to the right code without searching the whole tree. Written intent lets a
review agent judge a change against product goals and planned deprecations.

**Evidence signals.**
- `feature_map_paths` in `surface.json`; architecture or features docs.
- Domains from the overview with no mapping to directories.
- The same concept named differently across directories.
- `surface.json` `intent_doc_paths[]` (principles, non-goals, roadmap,
  deprecation plans, KPIs, PRDs, ADRs) and their `referenced_from`
  (instruction files that link them); an intent doc no instruction file
  links is invisible to agents.

**Deterministic fixes.** Add a feature map file with feature name, owning
paths, and entrypoints; add a check that every listed path exists and every
top-level feature directory is listed. Add an intent doc and link it from
AGENTS.md so review agents read product goals and deprecations.

**What stays prose.** Feature descriptions, the vocabulary itself, and the
intent docs' content.

**Rubric.** 0: no map. 1: stale or partial architecture doc. 2: current map
without a check. 3: current map validated by a check, plus intent docs
referenced from AGENTS.md.

## G09 Layered verification

**Statement.** Layer verification beyond example tests where it pays:
property-based tests for pure logic and parsers, model checking for
concurrency and protocols, proofs for the few invariants that must never
break.

**Why it helps agents.** Stronger oracles catch the plausible-but-wrong code
agents produce, which example tests often miss.

**Evidence signals.**
- `verification_tools` in `surface.json` (property-based libraries, model
  checkers, provers).
- Parsers, serialisers, state machines, concurrency code, and money or
  security logic with only example tests.
- `surface.json` `test_smells.no_assert_files[]` and
  `test_smells.snapshot_only_files[]`; also grep for tests asserting a
  mock's own return value. These are tautological tests that pass whatever
  the code does.

**Deterministic fixes.** Add property-based tests for round-trips and
invariants; add a model for the riskiest protocol; wire them into CI.
Delete tautological tests or rewrite them against real behaviour; add a
lint (e.g. require-assertions rules) where the language has one.

**What stays prose.** Which modules warrant which layer, if not obvious from
structure.

**Rubric.** 0: example tests only where stronger layers clearly pay. 1: a
property test or two. 2: property tests on the main risk areas. 3: each risk
area has the layer that fits it, run in CI.

## G10 Review verification artifacts

**Statement.** Review verification artifacts (test results, property
counterexamples, screenshots, traces, benchmark output) instead of reading
diffs line by line.

**Why it helps agents.** When CI produces artifacts that show behaviour, a
reviewer checks outcomes and agents get a clear acceptance bar.

**Evidence signals.**
- `ci_files[].commands`: whether CI publishes test reports, coverage,
  screenshots, or traces.
- PR or review templates and contribution docs that ask for evidence.

**Deterministic fixes.** Make CI publish the artifacts; add a PR template
section linking them; fail CI when an artifact is missing.

**What stays prose.** What a reviewer should look for in an artifact.

**Rubric.** 0: no artifacts. 1: test pass/fail only. 2: reports published,
not required. 3: artifacts published and required for merge.

## G11 Inner loop first

**Statement.** Fix the inner loop (fast local build, test, lint, and run)
before automating the outer loop (agents opening PRs, background agents,
CI bots).

**Why it helps agents.** An agent iterates as fast as the inner loop allows;
a slow or flaky loop multiplies across every automated run.

**Evidence signals.**
- Overview `build_system`, `test_system`, and fallback commands; whether one
  command runs the fast checks.
- CI-only checks with no local equivalent (`ci_files[].commands` versus
  `cli_entrypoints`).
- Instruction-file rules about waiting, retrying, or skipping slow steps.

**Deterministic fixes.** Add a single fast local check command; make CI call
the same command; split slow suites behind an explicit target.

**What stays prose.** When to run the slow suites.

**Rubric.** 0: no local command for the checks CI runs. 1: local commands
exist but differ from CI. 2: one local command, slow. 3: one fast local
command that CI also runs.

## G12 Agent self-verification

**Statement.** An agent can run each app like a user, observe the result,
and score it.

**Why it helps agents.** An agent that can drive the app and read a score
checks its own change end to end instead of stopping at "tests pass".

**Evidence signals.**
- `surface.json` `self_verification_tools[]` (playwright, cypress,
  puppeteer, selenium, CDP, simulators, pytest-benchmark, criterion,
  hyperfine, profilers and tracers).
- `skill_files[]` entries named verify or verification.
- Benchmark scripts that emit JSON output.

**Deterministic fixes.** Add one verification CLI or skill per app that
starts it, exercises a flow, and emits structured results; add a scored
metric for performance-sensitive paths.

**What stays prose.** Which flows matter most.

**Rubric.** 0: nothing agent-runnable. 1: manual or ad hoc verification.
2: an entry point for the main app, with unstructured output or no metric.
3: every app has a maintained entry point with structured output and a
scored metric.

## G13 Risk zones are explicit

**Statement.** One-way-door paths (data loss, migrations, infra, deploy,
databases) are listed and gated; two-way-door paths are open to autonomous
merge and sampled afterwards.

**Why it helps agents.** An agent can move fast where mistakes are cheap to
undo only when the expensive places are named and enforced.

**Evidence signals.**
- `surface.json` `risk_zone_paths[]` (CODEOWNERS, `migrations/`, `deploy/`,
  `infra/`, `terraform/`, `cdk/`, `k8s/`, `helm/`).
- Protected-path rules in repository or CI config.
- Whether `ci_files[].commands` treat those paths differently.

**Deterministic fixes.** Add CODEOWNERS or a path list for the one-way
areas, plus a CI check requiring human approval when a PR touches them.

**What stays prose.** Why an area is one-way, when that is not obvious from
its path.

**Rubric.** 0: no distinction between one-way and two-way paths. 1: risky
paths exist but are not listed. 2: listed, not enforced. 3: listed and
enforced, everything else open to autonomous merge.

## Trust ladder

The report maps adherence scores to the autonomy an agent can safely get.
Each level needs every minimum below it as well; report-render picks the
highest level whose minima all hold.

1. Read-only: the default; no minimum.
2. Act on tasks: G07, G11, G12 >= 2.
3. Own an outcome: additionally G01, G09, G10 >= 2.
4. Merge own PRs: additionally G11, G12 >= 3 and G13 >= 2.

Merge autonomy applies only outside G13 one-way paths; those keep a human
reviewer at every level.
