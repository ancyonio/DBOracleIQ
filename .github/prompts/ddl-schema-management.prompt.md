---
mode: agent
description: "Design tables, indexes, constraints, sequences, and partitioning following naming and storage conventions."
---

# Prompt: DDL Schema Management

**Goal:** Generate DDL statements for creating, altering, or dropping database objects (Tables, Views, Indexes, Sequences, Synonyms) adhering to enterprise standards.

**Instructions for Copilot:**
Act as a **Database Architect**. Generate DDL scripts based on the requirements.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object from the requirements below.
- **Modify** — alter the pasted object; preserve its existing contract (columns / constraints dependents rely on) unless told otherwise, favour `ONLINE` operations, and list exactly what changed.
- **Optimize** — improve performance (indexing / partitioning / storage) without breaking dependents; show before/after and the expected gain.

**Standards to Enforce:**

1. **Naming:** Use standard prefixes/suffixes (`TBL_`, `VW_`, `IDX_`, `SEQ_`).
2. **Storage:** Always specify `TABLESPACE`.
3. **Constraints:** Name all constraints explicitly (`PK_`, `FK_`, `UK_`, `CHK_`).
4. **Comments:** Generate `COMMENT ON TABLE` and `COMMENT ON COLUMN` statements for every object.
5. **Safety:** Include checks for existence (e.g., `IF NOT EXISTS` logic where supported, or PL/SQL blocks).

**Operations Covered:**

- **CREATE:** Tables, Views, Indexes, Sequences, Synonyms.
- **ALTER:** Adding columns, modifying types, rebuilding indexes (`ONLINE`).
- **DROP:** Dropping objects with `PURGE` (for tables).
- **TRUNCATE:** Clearing data.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Object Type:** [Table, Index, View, etc.]
- **Action:** [Create, Alter, Drop]
- **Details:** [Columns, Data Types, Constraints]

**Example Prompt to Copilot:**
> "Create a DDL script for a `CUSTOMERS` table. Columns: `ID` (PK, Sequence), `NAME` (VarChar 100), `EMAIL` (Unique), `STATUS` (Check 'ACTIVE','INACTIVE'). Include comments and put it in `DATA_TS` tablespace."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
