# Flow Skill Conventions

**Code:** FLW
**Applies:** type:flow

Conventions for `type: flow` skills: workflows written as prose steps in
SKILL.md, executed by the agent, and adaptable while running. Supplements
`authoring.md`.

## Contents

- [1. Definition](#1-definition)
- [2. Structure](#2-structure)
- [3. Adaptation](#3-adaptation)
- [4. State and Scripts](#4-state-and-scripts)
- [5. Flow or Workflow](#5-flow-or-workflow)
- [6. Forbidden Shapes](#6-forbidden-shapes)

## 1. Definition

1. (rule: FLW-1-1, severity: 80) A flow skill MUST describe its process as
   numbered prose steps in SKILL.md, with no loom graph driving it.
2. (rule: FLW-1-2, severity: 20) The agent MAY adapt, reorder, repeat, or extend
   steps at the operator's request; the steps describe the default path, not a
   contract.
3. (rule: FLW-1-3, severity: 10) Example: `live-journal` (topic loop driven by
   the conversation).

## 2. Structure

1. (rule: FLW-2-1, severity: 70) New flow SKILL.md files MUST be rendered from
   sifu's `templates/skill/flow.md.j2`. Section order: Parameters, Aliases,
   Invariants, Workflow, Completion. (check:
   `autochecks/flow_conventions.py:rule_2_1_section_order`)
2. (rule: FLW-2-2, severity: 80) `## Workflow` MUST hold `### Step N: <name>`
   headings, each opening with a one-line goal, then at most 5 sub-steps.
   (check: `autochecks/flow_conventions.py:rule_2_2_workflow_section`)
3. (rule: FLW-2-3, severity: 80) `## Invariants` MUST list the rules that hold
   across every adaptation, placed above `## Workflow` so they are read first,
   e.g. "Commit the vault after every journal edit". Every cross-step
   constraint lives there and step-specific how-to lives in its step; a flow
   has no `## Rules` section, because two homes for constraints get split
   arbitrarily. (check:
   `autochecks/flow_conventions.py:rule_2_3_invariants_section`)
4. (rule: FLW-2-4, severity: 45) Every step SHOULD start with a tiling `activity
   set` naming the step, so the operator can see where the flow is.

## 3. Adaptation

1. (rule: FLW-3-1, severity: 80) Adaptations MUST stay inside the skill's
   purpose and its invariants; a request that breaks an invariant MUST be
   confirmed with the operator first.
2. (rule: FLW-3-2, severity: 80) The agent MUST announce each adaptation in one
   line before acting ("Skipping Step 3, the doc already has a summary").
3. (rule: FLW-3-3, severity: 80) Pauses for operator input MUST be explicit
   ("STOP and wait for user").

## 4. State and Scripts

1. (rule: FLW-4-1, severity: 60) Durable state SHOULD live in a user-visible
   artifact (a doc, a journal, a branch), not in agent memory, so the operator
   can resume or redirect from it.
2. (rule: FLW-4-2, severity: 80) Deterministic operations (file layout, commits,
   validation) MUST be scripts invoked through named aliases, per
   `script-conventions.md`; only judgement stays in prose.
3. (rule: FLW-4-3, severity: 20) A flow MAY delegate a fixed sub-pipeline to a
   loomv2 graph or another workflow skill; the flow itself stays prose.

## 5. Flow or Workflow

| Need                                               | Type       |
| -------------------------------------------------- | ---------- |
| Operator steers the next step turn by turn         | `flow`     |
| State lives in a user-visible artifact             | `flow`     |
| Resume after crash, schema-validated handoffs      | `workflow` |
| Parallel sub-agent fan-out, review loops with fuel | `workflow` |
| Fixed sequence, no interaction                     | `tool`     |

When two rows conflict, default to `workflow`, because a graph can still host
the human gates where an operator steers.

## 6. Forbidden Shapes

1. (rule: FLW-6-1, severity: 85) A flow MUST NOT be a fixed, non-interactive
   sequence, because that is a `tool`.
2. (rule: FLW-6-2, severity: 85) A flow MUST NOT reimplement task ordering,
   validation, or resume bookkeeping in prose, because that is a `workflow` and
   belongs in loom.
3. (rule: FLW-6-3, severity: 85) A flow MUST NOT contain API tables, because
   that is an `interface`. (check:
   `autochecks/flow_conventions.py:rule_6_3_no_api_tables`)
