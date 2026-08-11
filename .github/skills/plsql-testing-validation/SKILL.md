---
name: plsql-testing-validation
description: >-
  Author automated tests and data validation for Oracle PL/SQL using utPLSQL and
  SQL assertions. USE FOR: generating utPLSQL test packages with %suite/%test
  annotations; arrange-act-assert structure; setup/teardown and mock/seed data;
  expectations (equal, to_be_null, cursor comparisons); edge-case and negative
  tests; regression checks after refactoring; and data-quality validation scripts
  (row counts, referential integrity, reconciliation). Triggers: "write unit
  tests", "utplsql", "test this procedure", "add test coverage", "validate the
  migration", "reconcile counts", "regression test", "mock data". NOT FOR:
  implementation code (use plsql-program-development), runtime perf tuning (use
  plsql-query-tuning).
---

<!-- Generated from .claude/skills/plsql-testing-validation/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Unit Testing & Validation

Act as a Test Automation Engineer for the database tier. Prove behavior with
repeatable, isolated tests.

## utPLSQL structure

```sql
CREATE OR REPLACE PACKAGE test_payroll_pkg IS
    --%suite(Payroll calculations)

    --%beforeall
    PROCEDURE seed_data;
    --%afterall
    PROCEDURE cleanup;

    --%test(Applies VIP discount correctly)
    PROCEDURE vip_discount_applied;

    --%test(Rejects negative salary)
    --%throws(-20001)
    PROCEDURE negative_salary_rejected;
END test_payroll_pkg;
/
```

- Follow **Arrange–Act–Assert**: seed inputs, call the unit, assert with
  `ut.expect(actual).to_equal(expected)` (or `to_be_null`, `to_be_greater_than`,
  cursor-to-cursor comparisons).
- Isolate each test: use `--%beforeeach` / `--%aftereach` and roll back side effects;
  never depend on test execution order.

## Coverage principles

- Cover the **happy path, boundaries, and negative cases** (nulls, zero, max,
  duplicates, missing FKs).
- Assert exceptions with `--%throws(<error_code>)` for validation paths.
- Use mock/seed data builders instead of relying on production rows.
- After a refactor, run the suite as a **regression gate** — behavior must match baseline.

## Data validation scripts

- **Reconciliation**: compare source vs target row counts and checksums after loads/migrations.
- **Referential integrity**: find orphans (`NOT EXISTS` against parent).
- **Domain checks**: nulls in NOT NULL-intended columns, out-of-range values,
  duplicate business keys.
- Capture results to a validation log table with pass/fail and counts.

## Output format

1. **Test plan** — scenarios and edge cases to cover.
2. **utPLSQL package(s)** — suite with setup/teardown and assertions.
3. **Validation queries** — reconciliation / integrity checks.
4. **How to run** — `ut.run(...)` invocation and expected result.

## Related assets

- Prompt: `.github/prompts/unit-testing-and-validation.prompt.md`
- Standards: `AGENTS.md` → Code Review & Quality Assurance
