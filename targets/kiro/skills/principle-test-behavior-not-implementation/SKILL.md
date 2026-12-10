---
name: principle-test-behavior-not-implementation
type: principle
description: Test what users of the code can observe, not how it works inside. MUST load whenever writing, changing, or keeping a test.
---

# Test Behavior, Not Implementation

A test should fail when behaviour breaks and keep passing when only internals
change. Drive the code through its public interface with concrete inputs and
derive expected values from the requirement, not from the code under test.

Assert on what callers observe: return values, errors by type, readable state,
and what external services receive. Rewrite tests pinned to private helpers or
call order. When code claims a case cannot happen, test the case where it does.
