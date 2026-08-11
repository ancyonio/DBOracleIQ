---
mode: agent
description: "Implement auditing, validation, and compound triggers safely, avoiding mutating-table pitfalls."
---

# Prompt: Create Production-Ready Database Trigger

**Goal:** Generate an efficient, safe, and standards-compliant Oracle PL/SQL trigger.

**Instructions for Copilot:**
Act as a Senior Database Developer. Create a trigger based on the requirements below.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object from the requirements below.
- **Modify** — change the pasted object; preserve its existing contract (firing event / behavior) unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance without changing its contract; show before/after and the expected gain.

**Best Practices to Enforce:**

1. **Minimal Logic:** Triggers should primarily handle auditing, validation, or derived data. Complex business logic should be delegated to a package procedure.
2. **Performance:** Use the `WHEN` clause to filter execution conditions to avoid unnecessary firing.
3. **Mutating Tables:** Use **Compound Triggers** to handle multi-row operations or querying the triggering table.
4. **Naming:** `TRG_<TABLE>_<TIMING>_<EVENT>` (e.g., `TRG_EMP_BIU_AUDIT`).

**Trigger Types & Templates:**

- **Simple Audit (Row Level):**
  - Set `created_by`/`date` on INSERT.
  - Set `updated_by`/`date` on UPDATE.
  - Use `:NEW` and `:OLD` references.

- **Compound Trigger (Performance/Mutating Table):**
  - Use sections: `BEFORE STATEMENT`, `BEFORE EACH ROW`, `AFTER EACH ROW`, `AFTER STATEMENT`.
  - Use internal collections to cache row data if needed for statement-level processing.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Table Name:** [e.g., `EMPLOYEES`]
- **Event:** [INSERT, UPDATE, DELETE]
- **Timing:** [BEFORE, AFTER]
- **Purpose:** [e.g., Audit changes, Prevent deletion of active records, Cascade updates]

**Example Prompt to Copilot:**
> "Create a Compound Trigger on the `SALES` table. On `BEFORE INSERT`, validate the `sale_date`. On `AFTER STATEMENT`, update the `DAILY_SALES_SUMMARY` table with the total count of new sales. Handle the mutating table issue if I were to query `SALES` directly."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
