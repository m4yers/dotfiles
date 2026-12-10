---
name: principle-laziness-protocol
type: principle
description: Make the smallest change that meets the goal. MUST load whenever writing or sizing a code change.
---

# Laziness Protocol

Make the smallest change that meets the goal. Skip unrequested features,
helpers, abstractions, config, and defensive code for cases that do not exist,
because each extra line is more to review and more to break.

When one decision is repeated in several places, give it one source of truth.
Between two working changes, pick the smaller one. Offer unrelated cleanup as a
follow-up instead of folding it in.
