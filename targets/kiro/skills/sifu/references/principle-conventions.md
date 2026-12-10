# Principle Skill Conventions

**Code:** PRN
**Applies:** type:principle

Conventions for skills with `type: principle`: one engineering rule that other
skills cite by name and load on demand. These supplement `authoring.md`.

## Contents

- [1. Definition](#1-definition)
- [2. Name and Frontmatter](#2-name-and-frontmatter)
- [3. Body](#3-body)
- [4. Forbidden Shapes](#4-forbidden-shapes)

## 1. Definition

1. (rule: PRN-1-1, severity: 80) A principle skill MUST state one engineering
   rule that other skills cite as `principle-<name>` and load on demand, e.g. a
   mjolnir playbook or invariant naming `principle-prove-it-works`.
2. (rule: PRN-1-2, severity: 80) A principle MUST cover exactly one rule; a
   second rule MUST become its own principle, because citing skills load a
   principle whole and expect one thing from it.
3. (rule: PRN-1-3, severity: 10) Example: `principle-prove-it-works`. Use
   `reference` instead when the content is a set of rules for one domain.

## 2. Name and Frontmatter

1. (rule: PRN-2-1, severity: 80) The directory name and the frontmatter `name`
   MUST both be `principle-<rule>` and match, because citing skills and mjolnir
   discover principles by that prefix. (check:
   `autochecks/principle_conventions.py:rule_2_1_name_prefix`)
2. (rule: PRN-2-2, severity: 80) The `description` MUST be one short sentence
   stating the rule at the logical level, then `MUST load whenever
   <condition>.`, the same trigger phrasing reference skills use. (check:
   `autochecks/principle_conventions.py:rule_2_2_description_shape`)

## 3. Body

1. (rule: PRN-3-1, severity: 80) The body MUST be `# <Title>` followed by one
   or two short prose paragraphs that state the rule, when it applies, and why.
   (check: `autochecks/principle_conventions.py:rule_3_1_body_shape`)
2. (rule: PRN-3-2, severity: 45) SKILL.md SHOULD fit on one screen, at most 25
   lines including frontmatter. (check:
   `autochecks/principle_conventions.py:rule_3_2_length`)
3. (rule: PRN-3-3, severity: 65) The body MUST be plain natural language, not
   an RFC 2119 rule list; `STY-1-4` does not apply to principles. (check:
   `autochecks/principle_conventions.py:rule_3_3_natural_language`)

## 4. Forbidden Shapes

1. (rule: PRN-4-1, severity: 85) A principle MUST NOT have any heading besides
   its H1 (no `## Rules`, `## Steps`, `## Workflow`), because extra sections
   turn the rule into a `reference` or a procedure. (check:
   `autochecks/principle_conventions.py:rule_4_1_no_sections`)
2. (rule: PRN-4-2, severity: 85) A principle MUST NOT contain numbered steps
   or procedures, because it is applied by judgement; procedures belong in
   `tool`, `workflow`, or `flow` skills. (check:
   `autochecks/principle_conventions.py:rule_4_2_no_steps`)
3. (rule: PRN-4-3, severity: 85) A principle MUST NOT ship files besides
   SKILL.md (no `scripts/`, `references/`, `templates/`, `schemas/`, or loom
   directories), because it is loaded as one file by name. (check:
   `autochecks/principle_conventions.py:rule_4_3_single_file`)
4. (rule: PRN-4-4, severity: 85) A principle MUST NOT have a `## Completion`
   section, because it has no run and no terminal state; `CMP-1-1` and
   `CMP-1-2` do not apply. (check:
   `autochecks/principle_conventions.py:rule_4_4_no_completion`)
