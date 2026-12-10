---
name: principle-prove-it-works
type: principle
description: Verify work against the real artifact before calling it done. MUST load whenever about to declare a task, step, or fix done.
---

# Prove It Works

Done means checked against the real thing: run the feature, read the actual
value, or inspect the diff. Compiling, cached output, timestamps, and anyone's
self-report do not count. An inconclusive check, or one on the wrong surface,
means not verified.

When a check fails, suspect how you observed it before the system. Prefer a
check you can rerun, like a script or test, and keep its output where the
operator can see it.
