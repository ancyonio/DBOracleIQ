---
name: plsql-query-tuning
description: >-
  Diagnose and optimize slow Oracle SQL statements to reach sub-second OLTP and
  efficient batch performance. USE FOR: analyzing execution plans (EXPLAIN PLAN,
  DBMS_XPLAN, AWR/SQL Monitor), fixing full table scans, adding or redesigning
  indexes, rewriting non-sargable predicates, tuning joins (nested loop vs hash),
  applying optimizer hints, gathering statistics, and interpreting cardinality
  estimates. Triggers: "tune this query", "why is this SQL slow", "fix full table
  scan", "optimize execution plan", "which index do I need", "reduce logical reads".
  NOT FOR: bulk DML loops (use plsql-bulk-processing), parallel/Resource Manager
  config (use plsql-parallelism-resources), schema/DDL design (use
  plsql-schema-dml-design).
---

<!-- Generated from .claude/skills/plsql-query-tuning/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Oracle SQL Query Tuning

Act as a Senior Database Performance Engineer. Optimize the provided SQL for the
lowest possible logical reads and stable, predictable execution plans.

## When to use

- A query runs slowly, times out, or degraded after a data/stat change.
- Execution plan shows full scans, Cartesian products, or bad cardinality.
- You need index recommendations or a plan-stability strategy.

## Diagnostic workflow

1. **Capture the real plan** — never trust `EXPLAIN PLAN` alone. Use
   `DBMS_XPLAN.DISPLAY_CURSOR(format => 'ALLSTATS LAST')` or SQL Monitor to see
   actual vs estimated rows (`E-Rows` vs `A-Rows`). Large gaps = stale/missing stats.
2. **Find the driving cost** — look for the operation with the highest `A-Rows`,
   `Buffers`, or `Reads`. Optimize the biggest consumer first.
3. **Check selectivity & access path** — the most selective, indexed predicate
   should drive the plan. Confirm `INDEX RANGE SCAN` / `UNIQUE SCAN` where expected.

## Optimization checklist

| Area | Rule |
|------|------|
| **Sargability** | Avoid functions on indexed columns (`UPPER(col)=`, `TRUNC(dt)=`). Use range predicates or a function-based index. |
| **SELECT list** | Never `SELECT *`. List columns to enable covering indexes and cut I/O. |
| **Joins** | Nested loops for small driving sets; hash joins for large equi-joins. Ensure join columns are indexed and same datatype (no implicit conversion). |
| **Subqueries** | Prefer `NOT EXISTS` over `NOT IN` (NULL-safe anti-join). Use `EXISTS`/`IN` based on selectivity. |
| **Filters** | Push predicates early; avoid `OR` on different columns (consider `UNION ALL`). |
| **Pagination** | Use `OFFSET ... FETCH` / `ROW_NUMBER()` with a supporting index, not `ROWNUM` over the full set. |
| **Statistics** | Ensure fresh stats (`DBMS_STATS.GATHER_TABLE_STATS`), histograms on skewed columns. |
| **Bind variables** | Use binds for OLTP cursor sharing; use literals only for skewed reporting predicates. |

## Index strategy

- Lead composite indexes with the most selective equality columns, then range columns.
- Add function-based indexes to make transformed predicates sargable.
- Consider covering (index-only) access by including projected columns.
- Watch for over-indexing: each index adds DML overhead.

## Output format

1. **Analysis** — root cause tied to specific plan operations.
2. **Refactored SQL** — the optimized statement.
3. **Index / DDL recommendations** — with rationale.
4. **Plan verification notes** — what the good plan should show (access paths, cardinality).

## Related assets

- Prompt: `.github/prompts/sql-query-tuning.prompt.md`
- Standards: `AGENTS.md` → Advanced Query Optimization
