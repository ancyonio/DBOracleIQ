---
mode: agent
description: "Write correct, set-based, performant INSERT, UPDATE, DELETE, and MERGE statements."
---

# Prompt: DML Data Manipulation

**Goal:** Generate efficient DML scripts for INSERT, UPDATE, DELETE, and MERGE operations, optimized for performance and data integrity.

**Instructions for Copilot:**
Act as a **Data Engineer**. Generate SQL scripts for data manipulation.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new statement from the requirements below.
- **Modify** — change the pasted statement; preserve its existing result semantics unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance (set-based rewrite, direct-path, better predicates) without changing the result; show before/after and the expected gain.

**Best Practices:**

1. **MERGE:** Prefer `MERGE` statements for "Upsert" (Update if exists, Insert if new) logic.
2. **Bulk Operations:** Use `INSERT ALL` for multi-table inserts.
3. **Performance:**
    - Use `/*+ APPEND */` for large direct-path inserts.
    - Use `RETURNING INTO` to get IDs or modified values back.
    - Avoid row-by-row processing; use set-based SQL.
4. **Safety:**
    - Always include a `WHERE` clause for UPDATE/DELETE.
    - Use `TRUNCATE` instead of `DELETE` for full table clears (DDL, but relevant here).

**Operations Covered:**

- **INSERT:** Single row, Subquery insert, Multi-table insert.
- **UPDATE:** Correlated updates, Bulk updates.
- **DELETE:** Conditional delete, Delete with subquery.
- **MERGE:** Source-Target synchronization.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Operation:** [Insert, Update, Delete, Merge]
- **Source:** [Table, View, Subquery]
- **Target:** [Table]
- **Logic:** [Join conditions, Filters]

**Example Prompt to Copilot:**
> "Write a MERGE statement to synchronize `SALES_FACT` from `SALES_STAGING`. Match on `SALE_ID`. Update `AMOUNT` and `STATUS` if matched. Insert new records if not matched. Log the count of merged rows."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
