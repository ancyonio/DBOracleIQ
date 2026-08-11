---
mode: agent
description: "Write transactional stored procedures with parameter validation and robust exception handling."
---

# Prompt: Create Production-Ready Stored Procedure

**Goal:** Generate an enterprise-grade Oracle PL/SQL stored procedure that adheres to strict production standards including error handling, auditing, and performance optimization.

**Instructions for Copilot:**
Act as a Senior Oracle Database Developer. Create a stored procedure based on the requirements below.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object from the requirements below.
- **Modify** — change the pasted object; preserve its existing contract (signature / behavior) unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance without changing its contract; show before/after and the expected gain.

**Requirements:**

1. **Naming Convention:** Use `<ENTITY>_<ACTION>_PROC` (e.g., `EMPLOYEE_UPDATE_PROC`).
2. **Security:** Use `AUTHID CURRENT_USER`.
3. **Parameters:**
    - Use descriptive prefixes (`p_`).
    - Include standard output parameters: `p_rows_affected`, `p_status_code`, `p_status_message`.
4. **Logic Flow:**
    - Initialize output parameters.
    - Validate inputs (raise specific exceptions for invalid data).
    - Use `FOR UPDATE NOWAIT` for row locking if updating existing records.
    - Perform DML operations.
    - Log changes to a history/audit table.
    - Commit transaction.
5. **Exception Handling:**
    - Handle specific exceptions (e.g., `NO_DATA_FOUND`, `DUP_VAL_ON_INDEX`).
    - Handle custom business exceptions.
    - Catch `OTHERS`, rollback, log error using a standard error handler, and raise.
6. **Performance:** Use bind variables and efficient SQL.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Table Name:** [e.g., employees]
- **Operation:** [e.g., Update Salary]
- **Business Rules:** [e.g., Salary must be between 30k and 500k, cannot update inactive employees]
- **Audit Requirements:** [e.g., Log old and new values to salary_history]

**Example Prompt to Copilot:**
> "Create a stored procedure named `ORDER_PROCESS_PROC` to update the status of an order in the `ORDERS` table. It should validate that the order is not already 'SHIPPED'. It needs to lock the row, update the status, log the change to `ORDER_HISTORY`, and handle concurrency errors."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
