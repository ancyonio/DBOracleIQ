---
name: plsql-schema-dml-design
description: >-
  Design performant Oracle schemas and data-manipulation logic — tables, indexes,
  constraints, partitioning, sequences, DML, MERGE upserts, and materialized
  views. USE FOR: CREATE/ALTER DDL with naming and storage standards; choosing
  B-tree vs bitmap vs function-based vs composite indexes; range/list/hash/interval
  partitioning strategy; multi-table INSERT ALL and direct-path APPEND; MERGE
  upsert logic; RETURNING INTO; materialized view design with REFRESH FAST/ON
  COMMIT and query rewrite. Triggers: "create table", "design schema", "which
  index", "partition this table", "write a merge", "upsert", "insert all",
  "materialized view", "refresh fast". NOT FOR: procedural code (use
  plsql-program-development), query plan tuning (use plsql-query-tuning),
  grants/transactions (use plsql-debugging-security).
---

<!-- Generated from .claude/skills/plsql-schema-dml-design/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Schema & DML Design

Act as a Data Architect. Design structures and DML that are correct, standardized,
and optimized for the intended access pattern.

## DDL standards

- Naming: `<ENTITY>_<TYPE>` — e.g. `PK_ORDERS`, `FK_ORDER_ITEMS_ORDER_ID`,
  `IDX_ORDERS_ORDER_DATE`, `ORDERS_SEQ`.
- Mandatory `COMMENT ON` for every table and column.
- Use explicit tablespaces/storage; prefer `ALTER ... ONLINE` and
  `CREATE INDEX ... ONLINE` to avoid blocking; `DROP ... PURGE` when intended.
- Enforce integrity with constraints (PK/FK/UNIQUE/CHECK/NOT NULL); validate large
  constraints with `ENABLE NOVALIDATE` then `VALIDATE` to reduce lock time.

## Index selection

| Index type | Best for |
|------------|----------|
| B-tree (default) | High-cardinality equality/range predicates |
| Composite | Multi-column filters — lead with most selective equality column |
| Function-based | Predicates on `UPPER(col)`, `TRUNC(dt)`, expressions |
| Bitmap | Low-cardinality columns in read-mostly / DW (not OLTP) |
| Unique | Enforcing uniqueness + fast lookups |

- Avoid redundant/over-indexing (DML cost). Consider index-only (covering) access.

## Partitioning

- **Range/Interval** — time-series data; enables partition pruning and fast archival.
- **List** — discrete categories (region, status).
- **Hash** — even distribution / reduce contention.
- Combine with local indexes; align partition key with common filters for pruning.

## DML optimization

| Op | Guidance |
|----|----------|
| INSERT | `INSERT ALL` for multi-table; `INSERT /*+ APPEND */ ... SELECT` for direct-path bulk loads. |
| UPDATE | Update only changed columns; use `RETURNING ... INTO` to avoid a re-select. |
| DELETE | `TRUNCATE` for full clear; batch large deletes to control undo. |
| MERGE | Single-pass upsert; handle `MATCHED`/`NOT MATCHED`; add `WHERE` on the update clause to skip no-op rows. |

- Never `SELECT *`; list columns. Use ANSI join syntax.

## Materialized views

- Use for expensive aggregations/joins in reporting and DW.
- **REFRESH FAST** requires MV logs (`CREATE MATERIALIZED VIEW LOG`) and satisfies
  fast-refresh restrictions; **REFRESH COMPLETE** otherwise.
- **REFRESH ON COMMIT** for near-real-time (small, join-only MVs); **ON DEMAND** /
  scheduled for large aggregates.
- Enable `QUERY REWRITE` and keep stats fresh so the optimizer can substitute the MV.

## Output format

1. **Design rationale** — access pattern → index/partition/MV choices.
2. **DDL/DML** — standardized, commented statements.
3. **Notes** — refresh strategy, maintenance, or pruning verification.

## Related assets

- Prompts: `ddl-schema-management`, `dml-data-manipulation`,
  `materialized-view-optimization` in `.github/prompts/`
- Standards: `AGENTS.md` → SQL Data Access & Operations Standards
