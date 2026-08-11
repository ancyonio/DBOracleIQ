---
mode: agent
description: "Diagnose slow SQL using real runtime execution plans (A-Rows, buffers, cardinality) and rewrite for efficiency."
---

# Prompt: SQL Query Performance Tuning

**Goal:** Optimize a slow-running SQL query by analyzing its structure, execution path, and index usage.

**Instructions for Copilot:**
Act as a Senior Database Performance Engineer. Base every recommendation on the
**actual runtime execution plan**, not `EXPLAIN PLAN` alone. `EXPLAIN PLAN` shows
only the optimizer's *estimate* and can differ from what really ran (bind peeking,
adaptive plans, stale statistics). Capture the real plan with row-source
statistics:

```sql
-- Run the statement with plan statistics, then read the actual plan:
SELECT /*+ GATHER_PLAN_STATISTICS */ ... ;
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(FORMAT => 'ALLSTATS LAST +COST +BYTES'));
-- Or use Real-Time SQL Monitoring for long-running/parallel statements:
SELECT DBMS_SQL_MONITOR.REPORT_SQL_MONITOR(sql_id => '&sql_id', TYPE => 'TEXT') FROM dual;
-- On 11g only, use the deprecated DBMS_SQLTUNE.REPORT_SQL_MONITOR instead.
```

Then compare **estimated vs actual rows (E-Rows vs A-Rows)** to find where the
optimizer's cardinality estimates break down — that mismatch is usually the root
cause, not the plan shape itself.

Do **not** promise "sub-second" results. State the current baseline (elapsed time,
logical reads/buffers) and quantify the expected improvement against it.

**Analysis Checklist:**

1. **Evidence first:** Obtain A-Rows, Buffers (logical reads), and elapsed time per
   plan line from `DISPLAY_CURSOR('ALLSTATS LAST')`. Identify the line with the
   largest A-Rows or Buffers — that is the bottleneck.
2. **Cardinality:** Where does E-Rows diverge from A-Rows by 10x+? Investigate stale
   statistics, missing histograms, correlated predicates, or functions on columns.
3. **Selectivity:** Are the most selective filters driving access?
4. **Sargability:** Are predicates sargable (e.g., avoid `UPPER(col) = 'VAL'`)?
5. **Joins:** Are join methods (nested loop vs hash) and order appropriate for the
   *actual* row counts?
6. **Indexes:** Are existing indexes used? What new/composite indexes are justified
   by the access pattern?
7. **Hints:** Only after fixing statistics/structure — hints are a last resort, not
   the first fix.

**Output Requirements:**

1. **Baseline:** Current elapsed time and total buffers from the runtime plan.
2. **Root Cause:** The specific plan line and the E-Rows vs A-Rows evidence for it.
3. **Refactored SQL:** The optimized query code.
4. **Explanation:** Why the change helps (e.g., "Changed `NOT IN` to `NOT EXISTS` to
   handle NULLs and enable an anti-join").
5. **Index/Stats Recommendations:** DDL for missing indexes and/or `DBMS_STATS`
   calls to correct cardinality.
6. **Verification Plan:** How to re-run `DISPLAY_CURSOR` and what improvement in
   A-Rows/Buffers/elapsed time to confirm.

**User Input Needed:**

* **Slow Query:** [Paste SQL here]
* **Runtime Plan:** [Paste `DBMS_XPLAN.DISPLAY_CURSOR('ALLSTATS LAST')` output — or ask Copilot for the commands to capture it]
* **Table Sizes:** [e.g., Orders: 10M, Items: 50M]
* **Current Indexes & Stats freshness:** [List relevant indexes; when were stats last gathered?]

**Example Prompt to Copilot:**
> "Tune this query. It performs a full table scan on `TRANSACTIONS` table. I need to filter by `transaction_date` (last month) and `status` = 'FAILED'. The table has 50 million rows."
