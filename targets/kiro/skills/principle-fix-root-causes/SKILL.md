---
name: principle-fix-root-causes
type: principle
description: Fix the first place the system went wrong, not where the symptom showed. MUST load whenever debugging a defect or choosing where a fix goes.
---

# Fix Root Causes

Reproduce the symptom, then keep asking why until you reach the first wrong
decision in the code; instrument and read real state when the path is unclear.
If the triggering state is legitimate, handle it where the code broke. If it
should never exist, find what produced it instead of guarding, retrying, or
swallowing it.

Fix every instance of the same fault, and when the cause took a deep dig,
suggest a cheap signal that would have shown it right away.
