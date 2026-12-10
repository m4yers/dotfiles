---
name: project-audit
type: workflow
description: Audits the current repository for how well coding agents can understand and operate it, and proposes code, lint, verification, and tighter AGENTS.md changes that enforce agent-friendly structure. Use when the user says "project audit", "audit this project", "agent-ready review", or "tighten AGENTS.md". Do NOT use for reviewing a diff or CR — use code-review for Gerrit CRs or crux-code-reviews for CRUX instead. Do NOT use for workspace intelligence alone — use project-overview instead. Do NOT use for designing a feature — use project-design instead.
---

# Project Audit

Audits a repository against thirteen agent-ready guidelines and proposes the smallest code, lint, dependency-rule, verification, and CLI changes that enforce them, plus a tighter AGENTS.md set. The run is suggest-only: every artefact lands under `<workdir>/audit/` and the workspace is never modified.

## Dependencies

- `loomv2` — graph execution.
- `tiling` — activity tracking.
- `editor` — file and diff display at human gates.
- `project-overview` — workspace intelligence, embedded as a subgraph.
- `template` — renders `report.md`.
- `secure-llm` — security frame for prompts that read workspace files.
- `cache` — cross-run findings baseline keyed by workspace, read by findings-merge and written by publish-output.

## Parameters

- **workspace** (default: current directory): repository to audit; canonicalised to an absolute path.
- **cache-mode** (default `read-write`): `read-write`, `read-only`, `write-only`, or `bypass`; passed to project-overview and to the findings baseline cache.
- **build-system** / **test-system** (default empty): overrides passed to project-overview.

Outputs land in `<workdir>/audit/`: `report.md`, `agents-md.patch`,
`proposed/`, `findings.json`, `surface.json`.

## Rules

1. A `ready` batch with exactly one agent task MAY run inline: read its
   `prompt_path`, follow it, write the output, then `runtime complete`.
   Two or more agent tasks MUST go to parallel sub-agents.
2. Human gates MUST be driven by the user; never auto-complete them.
3. A failed task aborts the run; report BLOCKED with `error_path`, do not
   re-run it. A dispatched agent task whose output is empty or fails
   `check-output.sh` is not failed yet: re-dispatch it once (Rule 10).
4. The workflow MUST NOT modify the audited workspace, because the skill is suggest-only; `publish-output` compares workspace fingerprints and fails on any change.
5. Every finding MUST cite `path:line` evidence; `findings-merge` drops citations that do not resolve.
6. Each finding MUST name the deterministic fix and the check that enforces it before any AGENTS.md prose; prose needs a `no_check_reason`.
7. Read [references/guidelines.md](references/guidelines.md) for guideline
   definitions; cite no other source.
8. Auditors MUST read the workspace themselves with grep and file reads, because each auditor is already one parallel workstream. The 13 `audit-guideline-*` tasks surface in one ready batch and MUST be dispatched in parallel.
9. Proposals are the smallest change that enforces a guideline; no speculative abstractions.
10. `runtime complete` MUST run in a separate tool turn after
    `$PA_ROOT/scripts/check-output.sh "$PA_WD" <task-address>` exits 0.
    Poll pending outputs every 5 minutes; after 6 polls (30 minutes)
    without a passing check, stop and report BLOCKED naming the task
    address and `output_path`. An empty or failing output gets one
    re-dispatch; a second failure is BLOCKED.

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
2. Get the next batch and parse the YAML response (shape: loomv2
   `schemas/next.yaml`):
   ```bash
   $PA_LOOM runtime next "$PA_WD"
   ```
3. If the command exits non-zero: BLOCKED; stderr carries
   `{failed_task, error_path}`. If `done: true`: go to Step 3.
4. Dispatch every `kind: agent` entry in `ready[]` in parallel per the
   agent-dispatch helper; these are independent sub-agent calls and MUST
   NOT be serialized.
5. Drive every `kind: human` entry in `ready[]` sequentially, after the
   agent dispatches, per the human-gate helper.
6. Complete each entry in its own tool turn (Rule 10), then repeat from
   sub-step 2:
   ```bash
   $PA_LOOM runtime complete "$PA_WD" <task-address>
   ```

### Step 3: Finish

1. Set tiling activity to Done:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Done"
   ```
2. Report the `status` field of the `publish-output` output per
   [Completion](#completion); with `DONE`, list its `issues`.


## Helper: Dispatch agent task


`$PA_LOOM runtime next` yields ready agent tasks with
their `prompt_path` already rendered from the task's materialised
`input.yaml`. If the batch holds exactly one agent task, run it inline:
`fs_read` the `prompt_path`, follow it, write the `output_path`.
Otherwise dispatch each entry via the `subagent` MCP tool with
`role: trusted` (grants file-read/write access).

The sub-agent's `prompt_template` should instruct it to `fs_read` the
`prompt_path` and follow it. The agent writes its output with
`$PA_LOOM output add`; it writes `output_path` directly only when the
task prompt says so.

Complete the task in a later tool turn than the dispatch: wait for the
sub-agent result, run
`$PA_ROOT/scripts/check-output.sh "$PA_WD" "<task-address>"`, and on exit 0
call `$PA_LOOM runtime complete "$PA_WD" "<task-address>"`. On a non-zero
exit, re-dispatch or report BLOCKED per Rule 10.

The `check-output.sh` runs have no dependencies; run them for all pending
tasks in one parallel batch, then complete each task in separate turns.

Dispatch independent entries in parallel via the `subagent` `stages`
array with no `depends_on`; complete them afterwards, one `complete`
per returned result.

Poll every dispatched entry until it completes; a completion notice
can be lost. Re-check each pending task with `check-output.sh` on the
Rule 10 schedule; once it exits 0, complete the task without waiting for
the notice.


## Helper: Drive human gate


Human tasks are conversational. Drive each gate in this order:

1. Read the rendered prompt at `message_path` and show the user its
   files with the editor:
   ```bash
   $PA_EDITOR show file <path>
   ```
2. STOP and wait for the user's reply. The user can accept, edit, or
   decline.
3. Record the user's verdict and any edits with `$PA_LOOM output add`
   against the task's `io.yaml/output`; write `output_path` directly only
   when the gate message says so.
4. In a separate tool turn after the write has succeeded, call
   `$PA_LOOM runtime complete "$PA_WD" "<task-address>"`.




## References

- [references/guidelines.md](references/guidelines.md) — the fix ladder, guidelines G01-G13 with evidence signals and adherence rubrics, and the trust ladder.


## Completion

| Status               | Criteria                                                   |
|----------------------|------------------------------------------------------------|
| `DONE`               | `publish-output` `status: DONE`: gate accepted; `report.md` and `agents-md.patch` written under `<workdir>/audit`; `workspace_unchanged`. List the accepted proposal-check `issues`. Intent: every finding has an enforceable fix and AGENTS.md keeps only judgment rules. |
| `DONE_WITH_CONCERNS` | `publish-output` `status: DONE_WITH_CONCERNS`: published, but `findings-merge` listed `empty_auditors` or the overview summaries were empty. Intent: name the guidelines or files the audit could not judge. |
| `BLOCKED`            | `runtime next` exits non-zero (including the workspace-changed guard), or `publish-output` `status: BLOCKED` (`gate_exhausted` after 3 revise rounds); report what each round changed. Intent: the user learns which task or round stopped the run and why. |
| `NEEDS_CONTEXT`      | Workspace missing or not a directory. Intent: the user learns which path to pass. |
