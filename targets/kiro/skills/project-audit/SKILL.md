---
name: project-audit
type: workflow
description: Audits the current repository for how well coding agents can understand and operate it, and proposes code, lint, verification, and tighter AGENTS.md changes that enforce agent-friendly structure. Use when the user says "project audit", "audit this project", "agent-ready review", or "tighten AGENTS.md". Do NOT use for reviewing a diff or CR — use cr-review instead. Do NOT use for workspace intelligence alone — use project-overview instead. Do NOT use for designing a feature — use project-design instead.
---

# Project Audit

Audits a repository against eleven agent-ready guidelines and proposes the smallest code, lint, dependency-rule, verification, and CLI changes that enforce them, plus a tighter AGENTS.md set. The run is suggest-only: every artefact lands under `<workdir>/audit/` and the workspace is never modified.

## Dependencies

- `loomv2` — graph execution.
- `tiling` — activity tracking.
- `editor` — file and diff display at human gates.
- `project-overview` — workspace intelligence, embedded as a subgraph.
- `template` — renders `report.md`.
- `secure-llm` — security frame for prompts that read workspace files.

## Parameters

- **workspace** (default: current directory): repository to audit; canonicalised to an absolute path.
- **cache-mode** (default `read-write`): `read-write`, `read-only`, `write-only`, or `bypass`; passed to project-overview.
- **build-system** / **test-system** (default empty): overrides passed to project-overview.

Outputs land in `<workdir>/audit/`: `report.md`, `agents-md.patch`, `proposed/`, `findings.json`, `surface.json`.

## Rules

1. A `ready` batch with exactly one agent task MAY run inline: read its
   `prompt_path`, follow it, write the output, then `runtime complete`.
   Two or more agent tasks MUST go to parallel sub-agents.
2. Human gates MUST be driven by the user; never auto-complete them.
3. A failed task aborts the run; report BLOCKED with `error_path`, do not
   re-run it.
4. The workflow MUST NOT modify the audited workspace, because the skill is suggest-only; `publish-output` compares workspace fingerprints and fails on any change.
5. Every finding MUST cite `path:line` evidence; `findings-merge` drops citations that do not resolve.
6. Each finding MUST name the deterministic fix and the check that enforces it before any AGENTS.md prose; prose needs a `no_check_reason`.
7. The guideline set lives only in [references/guidelines.md](references/guidelines.md). Skill files cite only references/guidelines.md, because the set is self-contained.
8. Auditors read the workspace directly with grep and file reads and MUST NOT spawn sub-agents, because each auditor is already one parallel workstream. The 11 `audit-guideline-*` tasks surface in one ready batch and MUST be dispatched in parallel.
9. Proposals are the smallest change that enforces a guideline; no speculative abstractions.
10. `runtime complete` MUST run in a separate tool turn after confirming
    `output_path` holds the required keys; poll pending outputs every 5
    minutes.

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
2. Run `$PA_LOOM runtime next "$PA_WD"` and parse the YAML response
   (shape: loomv2 `schemas/next.yaml`).
3. If the command exits non-zero: BLOCKED; stderr carries
   `{failed_task, error_path}`. If `done: true`: go to Step 3.
4. `kind: agent` entries in `ready[]`: see the agent-dispatch helper.
   `kind: human` entries: see the human-gate helper.
5. Complete each entry separately (Rule 10):
   `$PA_LOOM runtime complete "$PA_WD" <task-address>`, then repeat from
   sub-step 2.

### Step 3: Finish

1. Set tiling activity to Done:
   ```bash
   $PA_TILING activity set "project-audit(<workspace>): Done"
   ```
2. Report the status per [Completion](#completion).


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
sub-agent result, `fs_read` the `output_path` and confirm it holds every
`output.required` key, then call
`$PA_LOOM runtime complete "$PA_WD" "<task-address>"`. If the output is
empty or missing `output.required` keys, re-dispatch once; if it still
fails, stop and report BLOCKED with the task address.

Dispatch independent entries in parallel via the `subagent` `stages`
array with no `depends_on`; complete them afterwards, one `complete`
per returned result.

Poll every dispatched entry until it completes; a completion notice
can be lost. Re-check each pending `output_path` every 5 minutes; once
it holds every `output.required` key, complete the task without
waiting for the notice. After 6 polls (30 minutes) without the
required keys, stop and report BLOCKED naming the task address and the
`output_path` checked.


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

Wait for the user before completing. The user can accept, edit, or decline.
Capture their decision and any edits in the output file before
completing the task.




## References

- [references/guidelines.md](references/guidelines.md) — the fix ladder and guidelines G01-G11 with evidence signals and adherence rubrics.


## Completion

| Status               | Criteria                                                   |
|----------------------|------------------------------------------------------------|
| `DONE`               | Gate accepted; `report.md` and `agents-md.patch` written under `<workdir>/audit`; `publish-output` reports `workspace_unchanged`; proposal-check `issues == []`. |
| `DONE_WITH_CONCERNS` | Published, but proposal-check `issues` is non-empty, `findings-merge` listed `empty_auditors`, or the overview summaries were empty. |
| `BLOCKED`            | `runtime next` exits non-zero (including the workspace-changed guard), or `gate_exhausted` after 3 revise rounds; report what each round changed. |
| `NEEDS_CONTEXT`      | Workspace missing or not a directory. |
