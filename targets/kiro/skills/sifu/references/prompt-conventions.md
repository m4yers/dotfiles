# Prompt Skill Conventions

**Code:** PMT
**Applies:** type:prompt

Conventions for skills with `type: prompt`: a prose instruction the agent
carries out when the operator invokes it. These supplement `authoring.md`.

## Contents

- [1. Definition](#1-definition)
- [2. Frontmatter](#2-frontmatter)
- [3. Body](#3-body)
- [4. Forbidden Shapes](#4-forbidden-shapes)

## 1. Definition

1. (rule: PMT-1-1, severity: 80) A prompt skill MUST be one prose instruction
   the agent carries out when the operator invokes it: the task, what to
   produce, and the bar the result has to meet.
2. (rule: PMT-1-2, severity: 10) Use `flow` instead when the task needs
   ordered steps or invariants, `principle` for a rule other skills cite, and
   `reference` for passive domain rules loaded on a condition.

## 2. Frontmatter

1. (rule: PMT-2-1, severity: 80) The `description` MUST end with `Use when
   the user says "<phrase>"` triggers, not `MUST load whenever`, because a
   prompt runs when the operator asks for it, not as context for other work.
   (check: `autochecks/prompt_conventions.py:rule_2_1_description_trigger`)

## 3. Body

1. (rule: PMT-3-1, severity: 80) The body MUST be `# <Title>` followed by
   prose paragraphs addressed to the agent in the imperative. (check:
   `autochecks/prompt_conventions.py:rule_3_1_body_shape`)
2. (rule: PMT-3-2, severity: 45) SKILL.md SHOULD be at most 40 lines
   including frontmatter. (check:
   `autochecks/prompt_conventions.py:rule_3_2_length`)
3. (rule: PMT-3-3, severity: 20) The body MAY use RFC 2119 keywords where
   they sharpen an instruction; `STY-1-4` does not apply, so plain prose
   needs neither keywords nor `because` clauses.

## 4. Forbidden Shapes

1. (rule: PMT-4-1, severity: 85) A prompt MUST NOT have any heading besides
   its H1 (no `## Parameters`, `## Rules`, `## Invariants`, `## Steps`),
   because sections turn the instruction into a `flow` or `reference`; inputs
   are described in prose. (check:
   `autochecks/prompt_conventions.py:rule_4_1_no_sections`)
2. (rule: PMT-4-2, severity: 85) A prompt MUST NOT contain numbered steps,
   because ordered steps make it a `flow`. (check:
   `autochecks/prompt_conventions.py:rule_4_2_no_steps`)
3. (rule: PMT-4-3, severity: 85) A prompt MUST NOT ship files besides
   SKILL.md, because it is loaded as one file; a prompt that needs a script or
   reference file is a `flow` or `tool`. (check:
   `autochecks/prompt_conventions.py:rule_4_3_single_file`)
4. (rule: PMT-4-4, severity: 85) A prompt MUST NOT have a `## Completion`
   section, because its result is the agent's reply; `CMP-1-1` and `CMP-1-2`
   do not apply. (check:
   `autochecks/prompt_conventions.py:rule_4_4_no_completion`)
