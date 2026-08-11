---
applyTo: "sql/tests/**,**/*.tb.sql,**/test_*.pks,**/test_*.pkb,**/*_test.sql,**/ut_*.pks,**/ut_*.pkb"
---

# PL/SQL Test File Standards (utPLSQL)

Layered on top of [plsql.instructions.md](plsql.instructions.md) for test code.
Authoritative guidance: [AGENTS.md](../../AGENTS.md) → Unit Testing.

This corpus is a CI gate, not a formality: `scripts/validate-test-corpus.sh`
fails the build when `sql/tests/` is empty or has no `--%test` annotations,
because a job that skips silently is worse than one that fails.

## Structure

- Annotate suites: `--%suite`, `--%suitepath`, `--%test`,
  `--%beforeall`/`--%afterall`, `--%beforeeach`/`--%aftereach`.
- A spec without `--%suite` is dead code — `ut.run()` will never see it.
- Every `.pks` needs its `.pkb`, or installation fails at run time rather than
  at review time.
- Follow **Arrange–Act–Assert**. Assert with
  `ut.expect(actual, 'why this matters').to_equal(expected)`; the message is
  read by whoever is woken up by the failure.

## What to cover

- **Characterisation first.** Before refactoring anything, write tests that pin
  down what the code does *today* — including behaviour you consider wrong.
  You cannot preserve business behaviour you never captured.
- **Equivalence.** A rewrite is proven by comparing it against the code it
  replaces on identical data, not by testing it against its own expectations.
  See `ut_pkg_billing.bulk_matches_legacy`.
- **Boundaries**: empty set, single row, exactly one batch, one more than a
  batch (`LIMIT` off-by-one is the classic bulk-processing defect), null, zero,
  negative, maximum.
- **Negative cases**: missing parent rows, invalid input, absent configuration.
  Assert them with `--%throws(-20001)` rather than catching generically.
- **Idempotence** for anything using `MERGE` or "create if missing".

## Isolation

- No dependence on execution order.
- Code under test that **commits** cannot be rolled back by utPLSQL. Declare
  `--%rollback(manual)` and rebuild the fixture in `--%beforeeach` instead of
  pretending the automatic rollback works.
- Seed and tear down your own data in a reserved key range. Never assert against
  production rows.

## After a refactor

The suite is the regression gate. Green means behaviour matches the
pre-refactor baseline — that, plus a before/after performance comparison
normalised **per execution**, is what makes an optimisation reviewable:

```bash
python -m oracle_diag compare before.html after.html --repo .
```

A transaction-boundary change (row-by-row commit → batch commit) passes these
tests and still alters restart and recovery semantics. Say so in the change
record; it is a HIGH-risk change regardless of a green suite.
