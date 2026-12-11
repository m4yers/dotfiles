---
name: investigation
when: read-only question about how or why code or a system works, or whether a claim holds
route: playbook
---

# Investigation

Answer the question without editing anything. The question becomes a change
only by reroute to bug-fix or feature.

## Steps

1. Ultrathink about the question: trace the code it touches, running
   independent reads and greps in parallel. Use skills: `principle-no-rush`,
   `principle-guard-the-context-window`.
2. For why-questions, read the record (git log, blame, commit messages,
   linked docs) and mark inferences as inferred.
3. Check each claim against the code or a run, not memory. Use skills:
   `principle-prove-it-works`.
4. When the question picks between options or needs a judgment the code
   cannot settle, load the `think` skill and run it with the question and,
   as `context`, a summary of the findings from steps 1-3 with file:line
   citations. It runs under its own rules. Skip with a reason otherwise.
5. Write Overview / How it works / Where things live / Gotchas with file:line
   citations, or a recommendation with a tradeoffs table when the question
   picks between options. After step 4 ran, build on the top-ranked answer and
   check its claims against the code. Use skills: `principle-no-yapping`.
6. If the premise is wrong, say so.

## Reply

The answer first, then citations. These should be brief, at the logical level.
Use diagrams where it helps explanation, or you are explaining the flow or
structure of things For are-we-sure questions, give a real judgment, not a
hedge. After a `think` run, link its `report.md` and name the top-ranked model.
