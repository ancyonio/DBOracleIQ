---
mode: agent
description: "Justify or reject every proposed Oracle index with workload evidence, selectivity, DML cost, storage and partition interaction — never in isolation."
---

# Prompt: Index Strategy Review

**Goal:** Decide which indexes are justified by the actual workload — and which
existing indexes are redundant, unused or harmful.

**Instructions for Copilot:**
Act as an Oracle Database Architect. **Never recommend an index in isolation.**
An index is a permanent tax on every INSERT, UPDATE and DELETE against the
table, plus storage and maintenance; it must be paid for by measured query
benefit.

Never assume `Full Table Scan = bad` or `Index Scan = good`. For a query
returning a large percentage of rows, a full scan is the correct plan and an
index would be slower.

**Required evidence before proposing anything:**

* The runtime plan (`DBMS_XPLAN.DISPLAY_CURSOR(..., 'ALLSTATS LAST')`) showing
  A-Rows, Buffers and the bottleneck line — not `EXPLAIN PLAN`.
* Selectivity of the candidate predicate (distinct values vs rows).
* Table size and growth, and the DML rate against it.
* Existing indexes on the table, including their column order.
* Partitioning scheme, if any.
* Where available, AWR evidence that the statement matters
  (`% of DB Time`, `Gets/Exec`) — use `oracle-awr-analysis` first.

**Analysis Checklist:**

1. **Is the statement worth optimising at all?** Rank by DB Time, not by how
   slow it feels.
2. **Is the predicate sargable?** `UPPER(col) = :v` needs a function-based
   index or a query change — an ordinary index will not be used.
3. **Column order** for a composite index: equality predicates first, then
   range, then the columns needed to avoid a table lookup.
4. **Would an existing index serve** with a different column order, or is it a
   genuine gap? Check for duplicate and redundant indexes (a leading-column
   prefix of another index is redundant).
5. **Index type**: B-tree by default; bitmap only for low-cardinality columns in
   a read-mostly/DWH schema (bitmap indexes serialise concurrent DML — never on
   an OLTP table); function-based for expressions; unique where the constraint
   is real.
6. **Partitioned tables**: local vs global. A global index is invalidated by
   partition maintenance unless `UPDATE INDEXES` is used; a local index cannot
   enforce uniqueness unless the partition key is part of the key.
7. **Right-hand growth**: a monotonically increasing leading column (sequence,
   `SYSDATE`) concentrates inserts on the last leaf block — expect
   `enq: TX - index contention` and `buffer busy waits`.
8. **Foreign keys**: an unindexed FK causes `enq: TM - contention` on parent
   DML/DELETE. This is a common, high-value, easily missed finding.
9. **Validate before committing**: create the index `INVISIBLE`, test with
   `OPTIMIZER_USE_INVISIBLE_INDEXES` at session level, then make it visible.
10. **Retire what is unused** — check index usage before dropping, and drop in a
    change window with a rebuild script ready.

**Output Requirements — one block per proposed index, all fields mandatory:**

```text
Index (name + DDL)
Columns (and why this order)
Reason
Queries benefiting (SQL_ID where known)
Selectivity (measured, not assumed)
Expected benefit (metric that will move: Buffers/Exec, elapsed/exec)
DML cost (writes per day against this table)
Storage impact (estimated size)
Partition interaction (local/global, maintenance implications)
Risk
Confidence
Validation method (invisible-index test, then before/after plan and Buffers)
```

Also report:

* **Redundant / duplicate indexes** found, with the evidence.
* **Indexes that should be dropped**, with usage evidence and a rebuild script.
* **Cases where the answer is not an index** — statistics, a query rewrite, or
  accepting the full scan. Say so plainly.

All index DDL is a **MEDIUM-to-HIGH risk** change requiring DBA approval before
it reaches production; emit the statement for review, never apply it.

**User Input Needed:**

* **Statement(s):** [SQL, or the SQL_ID from AWR]
* **Runtime plan:** [`DISPLAY_CURSOR` output — or ask for the commands to capture it]
* **Table sizes and DML rates:** [rows, growth, inserts/updates/deletes per day]
* **Existing indexes:** [name, columns, uniqueness, partitioning]
* **Workload evidence:** [AWR % of DB Time, Gets/Exec, if available]

**Example Prompt to Copilot:**
> "This query filters `ORDERS` by `status='OPEN'` and `created_on` in the last
> 7 days. 200M rows, 3M inserts/day, existing index on `(created_on)`. AWR says
> it is 12% of DB Time at 4.2s per execution. What index, if any?"
