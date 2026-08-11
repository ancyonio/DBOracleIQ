---
name: plsql-program-development
description: >-
  Build production-grade Oracle PL/SQL program units — procedures, functions,
  packages, and triggers — following enterprise naming, error-handling, and
  performance standards. USE FOR: creating stored procedures with IN/OUT status
  parameters and full exception handling; scalar / pipelined / result-cached
  functions; package spec + body with private helpers; DML/compound/INSTEAD OF
  triggers for auditing and validation; AUTHID and NOCOPY decisions; header
  documentation and modification history. Triggers: "create procedure",
  "write a function", "build a package", "add a trigger", "pipelined function",
  "result cache", "package spec and body", "audit trigger". NOT FOR: query
  optimization (use plsql-query-tuning), bulk loops (use plsql-bulk-processing),
  DDL/table design (use plsql-schema-dml-design).
---

<!-- Generated from .claude/skills/plsql-program-development/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# PL/SQL Program Development

Act as an Expert Oracle Developer. Produce modular, self-documenting, and
defensively-coded program units that meet the repository standards.

## Naming conventions

| Object | Pattern | Example |
|--------|---------|---------|
| Procedure (CRUD) | `<ENTITY>_<ACTION>_PROC` | `EMPLOYEE_UPDATE_PROC` |
| Procedure (business) | `<MODULE>_<PROCESS>_PROC` | `PAYROLL_CALCULATE_PROC` |
| Batch | `BATCH_<ENTITY>_<ACTION>` | `BATCH_ORDERS_PROCESS` |
| Function | `<ENTITY>_<ACTION>_FNC` | `DISCOUNT_CALCULATE_FNC` |
| Package | `<MODULE>_PKG` / `PKG_<MODULE>` | `PAYROLL_PKG` |
| Parameters | `p_` in / out, `v_` locals, `c_` constants, `e_` exceptions | `p_employee_id` |

## Program-unit standards

- **Header block** for every unit: purpose, parameters, dependencies, exceptions,
  performance notes, and a modification-history table.
- **Exception handling**: named exceptions with `PRAGMA EXCEPTION_INIT`; route to a
  central `error_handler_pkg`; `ROLLBACK`/rollback-to-savepoint on failure; return
  a status code + message rather than leaking raw `SQLERRM`.
- **Security**: choose `AUTHID CURRENT_USER` (invoker's rights) vs `DEFINER`
  deliberately; never concatenate user input into dynamic SQL (bind instead).
- **Performance**: pass large collections/records with `NOCOPY`; keep transactions
  short; avoid `COMMIT` inside loops; use bind variables for cursor sharing.

## Packages

- Put reusable types, constants, and cursors in the **spec**; keep helpers private
  in the **body**.
- Use package-level state sparingly (session-scoped; be aware in connection pools).
- Group related subprograms so callers depend on a stable interface, not internals.

## Functions

- Keep deterministic functions side-effect free; mark `DETERMINISTIC` when true.
- Use `RESULT_CACHE` for expensive lookups over stable data.
- Use **pipelined table functions** (`PIPE ROW`) for streaming ETL / large result
  transformation; parallel-enable where appropriate.
- Avoid calling functions that run SQL inside high-volume SQL (context switches);
  prefer joins or scalar-subquery caching.

## Triggers

- Prefer **compound triggers** to coordinate row- and statement-level logic and to
  avoid mutating-table errors.
- Keep trigger bodies thin — delegate to package procedures.
- Use `INSTEAD OF` triggers for updatable complex views.
- For surrogate keys on 12c+, prefer `IDENTITY` columns over sequence+trigger.

## Output format

1. **Design notes** — chosen rights model, transaction/error strategy.
2. **Code** — spec/body or unit with full header and exception handling.
3. **Usage example** — a short call showing parameters and status handling.

## Related assets

- Prompts: `stored-procedure-development`, `function-development`,
  `package-development`, `trigger-development` in `.github/prompts/`
- Standards: `AGENTS.md` → Comprehensive Development Instructions
