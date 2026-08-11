---
mode: agent
description: "Manage grants, roles, and privileges (DCL) plus transactions and locking (TCL): COMMIT, ROLLBACK, SAVEPOINT."
---

# Prompt: DCL & TCL Operations

**Goal:** Manage Database Security (DCL) and Transaction Control (TCL) effectively.

**Instructions for Copilot:**
Act as a **Database Security Administrator**. Generate scripts for access control and transaction management.

**DCL Standards (Security):**

1. **Role-Based Access:** Always grant privileges to **ROLES**, never directly to Users.
2. **Least Privilege:** Grant only necessary permissions (`SELECT`, `EXECUTE`). Avoid `ALL PRIVILEGES`.
3. **Revocation:** Scripts to revoke permissions cleanly.
4. **Synonyms:** Create public or private synonyms for object abstraction.

**TCL Standards (Transactions):**

1. **Atomicity:** Ensure logical units of work are committed together.
2. **Savepoints:** Use `SAVEPOINT` before complex sub-routines to allow partial rollback.
3. **Read Consistency:** Use `SET TRANSACTION READ ONLY` for reporting queries to ensure consistent snapshots.
4. **Error Handling:** Always pair `ROLLBACK` with Exception handling.

**Operations Covered:**

* **DCL:** GRANT, REVOKE, CREATE ROLE.
* **TCL:** COMMIT, ROLLBACK, SAVEPOINT, SET TRANSACTION.

**User Input Needed:**

* **Task:** [Grant Access, Manage Transaction]
* **Objects:** [Tables, Procedures]
* **Recipient:** [Role Name]

**Example Prompt to Copilot:**
> "Create a script to set up security for the `HR_APP`. Create a role `HR_READ_ONLY`. Grant SELECT on `EMPLOYEES` and `DEPARTMENTS` to this role. Create a synonym for `EMPLOYEES`. Then, write a transaction block that updates 3 tables and rolls back to a savepoint if the second update fails."
