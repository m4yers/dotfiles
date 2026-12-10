# GD03 Layered verification

**Statement.** Layer verification beyond example tests where it pays:
property-based tests for pure logic and parsers, model checking for concurrency
and protocols, proofs for the few invariants that must never break.

**Why it helps agents.** Stronger oracles catch the plausible-but-wrong code
agents produce, which example tests often miss.

## Evidence signals

- `verification_tools` in `surface.json` (property-based libraries, model
  checkers, provers).
- Parsers, serialisers, state machines, concurrency code, and money or security
  logic with only example tests.
- `surface.json` `test_smells.no_assert_files[]` and
  `test_smells.snapshot_only_files[]`; also grep for tests asserting a mock's
  own return value. These are tautological tests that pass whatever the code
  does.

## Metrics

`score-guidelines` computes these from `surface.json` and the workspace
overview.

- `property_test_files`: test files importing a property-based or model checking
  tool from `verification_tools`.
- `tautological_test_share`: test files with no assertion or only snapshot
  assertions, divided by `max(test files, 1)`.
- `risk_module_coverage`: source files whose stem contains `pars`, `serial`,
  `codec`, `encod`, `decod`, `proto`, `state`, `lock`, `concurr`, `money`,
  `price`, `crypto`, or `auth` and is named in a property test file, divided by
  those source files; 1.0 when there are none.

## Adherence scale

`score-guidelines` returns the highest level whose conditions hold together with
every lower level's; level 0 otherwise.

```yaml
1:
  - property_test_files >= 1
  - tautological_test_share <= 0.10
2:
  - risk_module_coverage >= 0.40
  - tautological_test_share <= 0.05
3:
  - risk_module_coverage >= 0.80
  - tautological_test_share <= 0.01
```

## Fix ladder

Stop at the first rung that enforces GD03; skip rungs marked not applicable.
Prose needs a `no_check_reason`.

1. Code or API change: Separate pure logic from I/O so parsers, serialisers, and
   state machines can take property-based tests.
2. Lint or dependency rule: Enable a require-assertions lint where the language
   has one.
3. Test or check: Add property-based tests for round-trips and invariants, and a
   model for the riskiest protocol, run in CI. Delete tautological tests (no
   asserts, snapshot-only, asserting a mock's own return value) or rewrite them
   against real behaviour.
4. CLI or directory structure: Not applicable.
5. AGENTS.md prose: Which modules warrant which layer, when the structure does
   not make it obvious.
