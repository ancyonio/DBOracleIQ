---
mode: agent
description: "Create advanced database objects: external tables, object types, collections, and DBMS_SCHEDULER jobs."
---

# Prompt: Advanced Database Objects

**Goal:** Create and manage advanced database objects including External Tables, Scheduler Jobs, and Object Types.

**Instructions for Copilot:**
Act as a **Database Architect**. Generate DDL/PLSQL for the following advanced structures.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object from the requirements below.
- **Modify** — change the pasted object; preserve its existing contract and behavior unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance without changing its contract; show before/after and the expected gain.

**1. External Tables (ETL/Loading):**

- Use `ORGANIZATION EXTERNAL`.
- Define `ACCESS PARAMETERS` clearly (Delimiters, Date Formats).
- Specify `REJECT LIMIT`.
- Use for reading CSV/JSON files directly from the OS.

**2. Scheduler Jobs (Automation):**

- Use `DBMS_SCHEDULER` (not `DBMS_JOB`).
- Define `REPEAT_INTERVAL` using Calendar syntax (e.g., `FREQ=DAILY; BYHOUR=2`).
- Include error handling in the job action if it's a PL/SQL block.

**3. Object Types (OOP in DB):**

- Define `TYPE` (Spec) and `TYPE BODY` (Implementation).
- Use for complex data structures passed between procedures.
- Use `MAP` or `ORDER` methods for comparison if needed.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Object:** [External Table, Job, Type]
- **Details:** [File format for ET, Schedule for Job, Attributes for Type]

**Example Prompt to Copilot:**
> "Create an External Table `EXT_LOGS` to read a comma-separated log file. Then create a Scheduler Job `JOB_LOAD_LOGS` that runs every hour to insert data from `EXT_LOGS` into the main `APP_LOGS` table."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
