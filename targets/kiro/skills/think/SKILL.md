---
name: think
type: workflow
description: Answers hard questions by ranking independent answers from three vendor models. Use when the user says "think", "think hard", "deep think", "best of N".
---

# Think

Answers a hard question with a ranked comparison of independent answers from
three vendor models when depth outweighs latency.

## Parameters

- **question** (required): the complex question to answer.
- **context** (optional): a short summary of the active session (recent
  files, prior turns, error logs, tickets) used to bias rubric weights toward
  what matters for this question. Build it from the current session state;
  do not ask the user for it. Empty string when there is none.

## Aliases

Set these once, before Step 1:

```bash
TH_SKILLS=~/.kiro/skills
TH_ROOT=$TH_SKILLS/home/think
TH_LOOM=$TH_SKILLS/home/loomv2/scripts/loom.sh
TH_TILING=$TH_SKILLS/home/tiling/scripts/run-ttm.sh
TH_LABEL="<2-3 word summary of the question, e.g. MV refresh stall>"
```

## Rules

1. Every agent task MUST run as an isolated sub-agent, even when it is the
   only entry in a `ready` batch, because inlining would let one context see
   another task's work and break the independence the graph enforces.
2. Dispatch every ready entry to the sub-agent its `model` maps to in the
   agent-dispatch helper; the sub-agent's config pins the model.
3. If dispatch to a pinned model fails (e.g. `grok-4.7` is unavailable), run
   `$TH_LOOM runtime fail "$TH_WD" <task-address> --message <reason>` and
   stop with BLOCKED. Never substitute another model, because the run's
   three-vendor guarantee is the point.
4. Never batch `runtime complete` with a dispatch. Complete a task only
   after its sub-agent has returned, in a later tool turn.

## Workflow

### Step 1: Ingest

1. Set tiling activity:
   ```bash
   $TH_TILING activity set "think($TH_LABEL): Ingest"
   ```
2. Set caller state and the tiling layout:
   ```bash
   TH_QUESTION=$(cat <<'EOF'
   <the question parameter>
   EOF
   )
   TH_CONTEXT=$(cat <<'EOF'
   <the context parameter, or empty>
   EOF
   )
   eval "$($TH_TILING layout build)"
   ```
3. Init the run (auto workdir under `/tmp/think/`):
   ```bash
   TH_WD=$($TH_LOOM runtime init \
       --loom-root "$TH_ROOT/loom" \
       --set "question=$TH_QUESTION" \
       --set "context=$TH_CONTEXT")
   ```
4. If `runtime init` fails: NEEDS_CONTEXT. On success: proceed to Step 2.

### Step 2: Drive the loop

1. Set tiling activity:
   ```bash
   $TH_TILING activity set "think($TH_LABEL): Drive the loop"
   ```
2. Run next and parse the YAML response (shape: loomv2
   `schemas/next.yaml`):
   ```bash
   $TH_LOOM runtime next "$TH_WD"
   ```
3. Branch on the result: exit non-zero → BLOCKED (stderr carries
   `{failed_task, error_path}`); `done: true` → proceed to Step 3.
   Otherwise every `ready[]` entry is `kind: agent`; tool tasks already
   ran inside `runtime next`.
4. Dispatch every `ready[]` entry in parallel per the agent-dispatch
   helper, one sub-agent call per entry.
5. Complete each entry after its sub-agent returns, one call per entry,
   then repeat from sub-step 2:
   ```bash
   $TH_LOOM runtime complete "$TH_WD" "<task-address>"
   ```

### Step 3: Show the report

1. Set tiling activity:
   ```bash
   $TH_TILING activity set "think($TH_LABEL): Show the report"
   ```
2. `fs_read` `$TH_WD/report.md` (the fixed path publish-output writes)
   and present its contents inline in the chat together with that path.
   Do not open an external editor.

## Helper: Dispatch agent task

`$TH_LOOM runtime next` yields ready agent tasks with their `prompt_path`
already rendered from the task's materialised `input.yaml`. Dispatch every
entry, including a lone one, to the custom sub-agent its `model` maps to.
Kiro pins a sub-agent's model in its config (`~/.kiro/agents/<name>.json`),
not per call, so the sub-agent name selects the model:

| Entry `model`         | Sub-agent      |
|-----------------------|----------------|
| `claude-opus-5.5`     | `trusted-opus` |
| `gpt-5.6-sol`         | `trusted-gpt`  |
| `grok-4.7`            | `trusted-grok` |
| none (`rubric-build`) | `trusted-opus` |

A `model` missing from this table, or a sub-agent missing from the session,
is a failed pinned dispatch (Rule 3).

The sub-agent's prompt should instruct it to `fs_read` the `prompt_path`
and follow it. The agent MUST write its output only via `$TH_LOOM output
init` and `$TH_LOOM output add`, as the rendered prompt instructs; it never
hand-writes `output.yaml`.

Complete the task in a separate tool turn after the sub-agent returns.
`runtime complete` validates the output against the task's `io.yaml`; treat
its exit code as the check. A non-zero exit (from missing, empty, or invalid
output) marks the task failed; stop with BLOCKED naming the task and its
`schema-error.yaml`. Do not re-dispatch.

A completion notice can be lost, so poll each pending entry every 5 minutes.
After 3 polls (15 minutes) with no sub-agent result, run
`$TH_LOOM runtime fail "$TH_WD" "<task-address>" --message <reason>` and stop
with BLOCKED, naming the task and the polls made.

## Completion

| Status               | Criteria                                                       |
|----------------------|----------------------------------------------------------------|
| `DONE`               | Report shown; ranking lists answer-1..3; no rejected compare   |
| `DONE_WITH_CONCERNS` | Report shown, but `rejected_judgments` is non-empty            |
| `BLOCKED`            | `runtime next` or `complete` failed, or pinned dispatch failed |
| `NEEDS_CONTEXT`      | `question` missing or blank (`init` or `ingest-input` failed)  |

Intent of each status:

- `DONE`: the user gets a decisive ranking of three independent vendor
  answers, built from every compare. Intransitivity cycles are reported in
  the report, not as a concern.
- `DONE_WITH_CONCERNS`: a ranking exists, but some compares were dropped,
  so it rests on fewer judgments. If every compare was rejected, no
  compare fed the ranking; report BLOCKED instead.
- `BLOCKED`: the run cannot produce a trustworthy ranking without help.
- `NEEDS_CONTEXT`: the user must supply the question.
