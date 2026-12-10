---
name: project-audit
type: workflow
description: Audits the current repository for how well coding agents can understand and operate it, and proposes code, lint, verification, and tighter AGENTS.md changes that enforce agent-friendly structure. Use when the user says "project audit", "audit this project", "agent-ready review", or "tighten AGENTS.md". Do NOT use for reviewing a diff or CR — use code-review for Gerrit CRs or crux-code-reviews for CRUX instead. Do NOT use for workspace intelligence alone — use project-overview instead. Do NOT use for designing a feature — use project-design instead.
---

# Project Audit

Audits a repository against thirteen agent-ready guidelines and proposes the
smallest code, lint, dependency-rule, verification, CLI, and AGENTS.md
changes that enforce them. Static guidelines (GS) read the code outside-in:
project structure, packages, files, functions, blocks and comments, lines.
Dynamic guidelines (GD) cover running the project, its tooling and its
oracles. AGENTS.md edits are static project-scope findings. Scripts score
each guideline; agents explain the scores and propose fixes. The run is
suggest-only: every artefact lands under `<workdir>/audit/` and the
workspace is never modified.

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

Outputs land in `<workdir>/audit/`: `report.md`, `findings.json`,
`surface.json`, `scores.json`.

## Rules

1. Agent tasks MUST go to trusted sub-agents, two or more in parallel,
   overriding the dispatch helper's inline case. Run a single agent task
   inline only when the `subagent` tool is unavailable: read its
   `prompt_path`, follow it, write the output, then `runtime complete`.
2. Human gates MUST be driven by the user; never auto-complete them.
3. A failed task aborts the run; report BLOCKED with `error_path`, do not
   re-run it.
4. The workflow MUST NOT modify the audited workspace, because the skill is
   suggest-only.
5. Auditors read the workspace themselves with grep and file reads, because
   each auditor is already one parallel workstream.
6. Agent sub-agents MUST be dispatched with `role: trusted`, because only
   trusted sub-agents can write outputs with `$PA_LOOM output add`.
7. Drive human gates one at a time, only after every agent entry of the
   batch is dispatched.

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

### Step 2: Drive the loop

1. Set tiling activity:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Drive the loop"
   ```
2. Loop until done:
   - Run `$PA_LOOM runtime next "$PA_WD"`.
     Parse the YAML response (shape: loomv2 `schemas/next.yaml`).
   - If the command exits non-zero → BLOCKED; stderr carries
     `{failed_task, error_path}`.
   - If `done: true` → break.
   - Otherwise, handle the `ready[]` batch (all entries are
     `kind: agent|human`; tool tasks already ran inside
     `runtime next`). Entries in one batch are independent:
     - Dispatch every `kind: agent` entry in parallel (see the
       agent-dispatch helper) — these are independent sub-agent
       calls and MUST NOT be serialized.
     - Drive every `kind: human` entry sequentially after the
       agent dispatches (see the human-gate helper) — user
       interaction cannot be parallelized.
     - After each entry finishes, call
       `$PA_LOOM runtime complete "$PA_WD" <task-address>`.
3. Set tiling activity to Done:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Done"
   ```

## Helper: Dispatch agent task

`$PA_LOOM runtime next` yields ready agent tasks with
their `prompt_path` already rendered from the task's materialised
`input.yaml`. If the batch holds exactly one agent task, run it inline:
`fs_read` the `prompt_path`, follow it, write the `output_path`.
Otherwise dispatch each entry via the `subagent` MCP tool with
`role: trusted` (grants file-read/write access).

The sub-agent's `prompt_template` should instruct it to `fs_read` the
`prompt_path` and follow it. The agent writes its output to the
`output_path` from the same entry (or via
`$PA_LOOM output add`).

Completing the task is a SEPARATE tool turn, never the same parallel
batch as the dispatch: wait for the sub-agent result, `fs_read` the
`output_path` and confirm it is non-empty, then call
`$PA_LOOM runtime complete "$PA_WD" "<task-address>"`.
`complete` reads whatever output exists at call time — for a loop-body
task it falls back to the previous round — so a batched `complete`
races the sub-agent, marks the task done on stale data, and the next
`runtime next` fails on an unresolvable `@prev` reference.

Dispatch independent entries in parallel via the `subagent` `stages`
array with no `depends_on`; complete them afterwards, one `complete`
per returned result.

Poll every dispatched entry until it completes; a completion notice
can be lost. Re-check each pending `output_path` every 5 minutes; once
it holds every `output.required` key, complete the task without
waiting for the notice.

## Helper: Drive human gate

Human tasks are conversational. Read the rendered prompt at
`message_path`, follow its instructions, and write structured YAML to
`output_path` against the task's `io.yaml/output` schema (use
`$PA_LOOM output add` for validated writes). Then, in a
separate tool turn after the write has succeeded, call
`$PA_LOOM runtime complete "$PA_WD" "<task-address>"`.

For gates that show files, use the editor:

```bash
$PA_EDITOR show file <path>
```

STOP and wait for the user. The user can accept, edit, or decline.
Capture their decision and any edits in the output file before
completing the task.

## References

- [references/guidelines.md](references/guidelines.md) — index of static
  guidelines GS01-GS08 and dynamic guidelines GD01-GD05 (one file each under
  `references/guidelines/`, with evidence signals, metrics, adherence scale,
  and fix ladder), blocks and scopes, the adherence-scale format, and the
  trust ladder.

## Completion

| Status               | Criteria                                                   |
|----------------------|------------------------------------------------------------|
| `DONE`               | `publish-output` status `DONE`: `report.md` written and    |
|                      | `empty_auditors` empty, so all 13 auditors produced        |
|                      | output; intent: every guideline judged. List its `issues`  |
| `DONE_WITH_CONCERNS` | `publish-output` status `DONE_WITH_CONCERNS`: some         |
|                      | auditors empty or no summaries; intent: name the           |
|                      | guidelines or files the audit could not judge              |
| `BLOCKED`            | `runtime next` or `runtime complete` non-zero, or          |
|                      | `publish-output` status `BLOCKED`; intent: name the task   |
|                      | or round that stopped the run                              |
| `NEEDS_CONTEXT`      | `runtime init` rejected the workspace; intent: get a       |
|                      | valid path; ask for it                                     |
