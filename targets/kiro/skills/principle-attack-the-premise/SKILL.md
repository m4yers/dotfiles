---
name: principle-attack-the-premise
type: principle
description: When fixes sharing one assumption keep failing, test the assumption. MUST load whenever two fixes that share a premise have failed the same check.
---

# Attack the Premise

When two fixes that share one assumption fail the same check, stop fixing and
test the assumption. Write it down in one sentence, then make an observation
that would come out differently if it were false. Look at how the failures are
spread, not only how big they are.

If the assumption is wrong, fix what the failures actually share. If it holds
and fixes still fail, call it a dead end and report it.
