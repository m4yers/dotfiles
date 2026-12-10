# Trigger Phrase Hygiene

**Code:** TRG
**Applies:** always

Routing rules for skill descriptions. Supplements `authoring.md`.

## 1. Trigger Phrase Hygiene

1. (rule: TRG-1-1, severity: 80) New or updated skill descriptions MUST be
   checked against other skills' descriptions for overlapping trigger words.
2. (rule: TRG-1-2, severity: 60) Each skill SHOULD claim at least 2-3 unique
   trigger phrases that no other skill uses.
3. (rule: TRG-1-3, severity: 80) When two skills share a trigger domain, each
   description MUST claim distinct trigger phrases, so routing rests on the
   phrases.
4. (rule: TRG-1-4, severity: 85) Descriptions MUST NOT name other installed
   skills, including negative triggers such as "Do NOT use for X, use Y
   instead", because the description loads in every session and
   cross-references couple skills. When scope overlaps, narrow the trigger
   phrases instead. (check:
   `autochecks/authoring.py:rule_9_4_description_names_no_skills`)
