---
name: project-audit
type: workflow
description: Audits the current repository for how well coding agents can understand and operate it, and proposes code, lint, verification, and tighter AGENTS.md changes that enforce agent-friendly structure. Use when the user says "project audit", "audit this project", "agent-ready review", or "tighten AGENTS.md". Do NOT use for reviewing a diff or CR — use code-review for Gerrit CRs or crux-code-reviews for CRUX instead. Do NOT use for workspace intelligence alone — use project-overview instead. Do NOT use for designing a feature — use project-design instead.
---

# Project Audit

Audits a repository against thirteen agent-ready guidelines and proposes the
smallest code, lint, dependency-rule, verification, and CLI changes that
enforce them, plus a tighter AGENTS.md set. Scripts score each guideline;
agents explain the scores and propose fixes. The run is suggest-only: every
artefact lands under `<workdir>/audit/` and the workspace is never modified.

## Dependencies

- `loomv2` — graph execution.
- `tiling` — activity tracking.
- `editor` — file and diff display at human gates.
- `project-overview` — workspace intelligence, embedded as a subgraph.
- `template` — renders `report.md`.
- `secure-llm` — security frame for prompts that read workspace files.
- `cache` — cross-run findings baseline keyed by workspace, read by
  findings-merge and written by publish-output.

## Parameters

- **workspace** (default: current directory): repository to audit;
  canonicalised to an absolute path.
- **cache-mode** (default `read-write`): `read-write`, `read-only`,
  `write-only`, or `bypass`; passed to project-overview and to the findings
  baseline cache.
- **build-system** / **test-system** (default empty): overrides passed to
  project-overview.

Outputs land in `<workdir>/audit/`: `report.md`, `agents-md.patch`,
`proposed/`, `findings.json`, `surface.json`, `scores.json`.

## Rules

1. A `ready` batch with exactly one agent task MAY run inline: read its
   `prompt_path`, follow it, write the output, then complete it. Two or more
   agent tasks MUST go to parallel sub-agents.
2. Human gates MUST be driven by the user; never auto-complete them.
3. A failed task aborts the run; report BLOCKED with `error_path`, do not
   re-run it.
4. The workflow MUST NOT modify the audited workspace, because the skill is
   suggest-only; `publish-output` compares workspace fingerprints and fails
   on any change.
5. Every finding MUST cite `path:line` evidence; `findings-merge` drops
   citations that do not resolve.
6. Each finding MUST name the deterministic fix and the check that enforces
   it before any AGENTS.md prose; prose needs a `no_check_reason`.
7. Read [references/guidelines.md](references/guidelines.md), the index of
   the per-guideline files under `references/guidelines/`, for guideline
   definitions; cite no other source.
8. Auditors read the workspace themselves with grep and file reads, because
   each auditor is already one parallel workstream. The 13
   `audit-guideline-*` tasks surface in one ready batch and MUST be
   dispatched in parallel.
9. Proposals are the smallest change that enforces a guideline; no
   speculative abstractions.
10. Every task MUST be completed with `$PA_ROOT/scripts/complete-task.sh`, in
    a separate tool turn after its agent or gate returned. Exit 10: poll
    again in 5 minutes, or run it with `--redispatch` and dispatch again if
    the agent already returned. Exit 20: stop and report BLOCKED with the
    task address and `output_path`.
11. `score-guidelines` owns adherence and `findings-merge` owns severity;
    auditors report the reasons behind their verdict and one finding per
    failed condition, because the skill removes every judgment call a script
    can make.
12. Agent sub-agents MUST be dispatched with `role: trusted`, because only
    trusted sub-agents can write outputs with `$PA_LOOM output add`.

## Workflow

### Step 1: Ingest

1. Set tiling activity:
   ```bash
   PA_TILING=~/.kiro/skills/home/tiling/scripts/run-ttm.sh
   $PA_TILING activity set "project-audit(<workspace>): Ingest"
   ```
2. Set up aliases, caller state, and the tiling layout:
   ```bash
   PA_SKILLS=~/.kiro/skills
   PA_ROOT=$PA_SKILLS/home/project-audit
   PA_LOOM=$PA_SKILLS/home/loomv2/scripts/loom.sh
   PA_EDITOR=$PA_SKILLS/home/editor/scripts/run-editor.sh
   PA_COMPLETE=$PA_ROOT/scripts/complete-task.sh
   PA_WORKSPACE="${PA_WORKSPACE:-$PWD}"
   PA_CACHE_MODE="${PA_CACHE_MODE:-read-write}"
   PA_BUILD_SYSTEM="${PA_BUILD_SYSTEM:-}"
   PA_TEST_SYSTEM="${PA_TEST_SYSTEM:-}"
   eval "$($PA_TILING layout build)"
   ```
3. Init the run (auto workdir under `/tmp/project-audit/`):
   ```bash
   PA_WD=$($PA_LOOM runtime init \
       --loom-root "$PA_ROOT/loom" \
       --set workspace="$PA_WORKSPACE" --set cache_mode="$PA_CACHE_MODE" \
       --set build_system_override="$PA_BUILD_SYSTEM" \
       --set test_system_override="$PA_TEST_SYSTEM")
   ```
4. If `runtime init` fails: NEEDS_CONTEXT. On success: proceed to Step 2.

### Step 2: Advance and dispatch

1. Set tiling activity:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Advance and dispatch"
   ```
2. Get the next batch and parse the YAML response (shape: loomv2
   `schemas/next.yaml`):
   ```bash
   $PA_LOOM runtime next "$PA_WD"
   ```
3. If the command exits non-zero: BLOCKED; stderr carries
   `{failed_task, error_path}`. If `done: true`: go to Step 4.
4. Dispatch every `kind: agent` entry in `ready[]` in parallel per the
   agent-dispatch helper.
5. Drive every `kind: human` entry in `ready[]` sequentially, after the
   agent dispatches, per the human-gate helper. Then go to Step 3.

### Step 3: Complete tasks

1. Set tiling activity:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Complete tasks"
   ```
2. For one returned entry per tool turn, check and complete it (Rule 10):
   ```bash
   $PA_COMPLETE "$PA_WD" <task-address>
   ```
3. When every entry of the batch has completed, go to Step 2.

### Step 4: Finish

1. Set tiling activity to Done:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Done"
   ```
2. Report the `status` field of the `publish-output` output per
   [Completion](#completion); with `DONE`, list its `issues`.

## Helper: Dispatch agent task

Dispatch each entry via the `subagent` tool with `role: trusted` (Rule 12),
all entries of one batch in a single `stages` array with no `depends_on`.
The sub-agent's `prompt_template` tells it to `fs_read` the entry's
`prompt_path` and follow it, writing its output with `$PA_LOOM output add`.

## Helper: Drive human gate

1. Read the rendered prompt at `message_path` and show the user its files
   with the editor:
   ```bash
   $PA_EDITOR show file <path>
   ```
2. STOP and wait for the user's reply. The user can accept, edit, or
   decline.
3. Record the user's verdict and any edits with `$PA_LOOM output add`
   against the task's `io.yaml/output`.
4. Complete it in Step 3 like any other entry; on exit 10, re-record the
   output once from the user's words.

## References

- [references/guidelines.md](references/guidelines.md) — index of guidelines
  G01-G13 (one file each under `references/guidelines/`, with evidence
  signals, metrics, adherence scale, and fix ladder), the adherence-scale
  format, and the trust ladder.

## Completion

| Status               | Criteria                                                  |
|----------------------|-----------------------------------------------------------|
| `DONE`               | `publish-output` status `DONE`; `report.md` and           |
|                      | `agents-md.patch` written; list its `issues`              |
| `DONE_WITH_CONCERNS` | `publish-output` status `DONE_WITH_CONCERNS`; name the    |
|                      | guidelines or files the audit could not judge             |
| `BLOCKED`            | `runtime next` non-zero, `complete-task.sh` exit 20, or   |
|                      | `publish-output` status `BLOCKED`; name the task or round |
| `NEEDS_CONTEXT`      | `runtime init` rejected the workspace; ask for the path   |
