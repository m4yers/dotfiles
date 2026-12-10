---
name: principle-guard-the-context-window
type: principle
description: Keep the main context for decisions and send bulk work elsewhere. MUST load whenever deciding whether to act directly or delegate to a sub-agent.
---

# Guard the Context Window

Do sequential single-file work, reads, and greps yourself; a sub-agent costs
more than the read it replaces. Delegate only independent parallel work or bulk
reads that would flood the main context, give the sub-agent file pointers, and
take back a summary with evidence rather than raw output.

Send long command output to a file and bring in only the lines that matter.
Batch independent reads and loads in parallel.
