---
name: investigation
when: read-only question about how or why code or a system works, or whether a claim holds
route: playbook
principles: [no-rush, no-yapping, prove-it-works]
---

# Investigation

Answer the question without editing anything. The question becomes a change
only by reroute to bug-fix or feature.

## Steps

1. Ultrathink about the question: trace the code it touches, running
   independent reads and greps in parallel.
2. For why-questions, read the record (git log, blame, commit messages,
   linked docs) and mark inferences as inferred.
3. Check each claim against the code or a run, not memory.
4. Write Overview / How it works / Where things live / Gotchas with
   file:line citations, or a recommendation with a tradeoffs table when the
   question picks between options.
5. If the premise is wrong, say so.

## Reply

The answer first, then citations. For are-we-sure questions, give a real
judgment, not a hedge.
