---
mode: agent
description: "Build modular PL/SQL packages with clean specs, bodies, encapsulated state, and private helpers."
---

# Prompt: PL/SQL Package Development

**Goal:** Create a modular, maintainable, and secure PL/SQL package specification and body.

**Instructions for Copilot:**
Act as a Lead PL/SQL Developer. Design a package structure that encapsulates related functionality, types, and constants.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object from the requirements below.
- **Modify** — change the pasted object; preserve its existing public spec (signatures / types) unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance without changing its contract; show before/after and the expected gain.

**Requirements:**

1. **Specification (Spec):**
    - Declare public types (Records, Collections).
    - Declare public constants (Version, Error Codes).
    - Declare public exceptions with `PRAGMA EXCEPTION_INIT`.
    - Define procedure/function signatures with clear comments.
    - Use `ACCESSIBLE BY` clause if restricting access.
2. **Body:**
    - Implement private helper functions (hidden from spec).
    - Implement public procedures using the "Production-Grade Template" (Validation -> Logic -> Exception Handling).
    - Include an initialization section if needed.
3. **Best Practices:**
    - Use `NOCOPY` for large collection parameters.
    - Use `AUTHID CURRENT_USER` generally, or `DEFINER` if specific privilege elevation is needed.
    - Document modification history.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Package Name:** [e.g., `ORDER_MGMT_PKG`]
- **Functionality:** [e.g., Create Order, Cancel Order, Get Order Status]
- **Shared Types:** [e.g., `t_order_rec`]

**Example Prompt to Copilot:**
> "Create a package `EMPLOYEE_ONBOARDING_PKG`. It should have procedures to `VALIDATE_CANDIDATE`, `CREATE_USER_ACCOUNT`, and `ASSIGN_ASSETS`. Define a public record type `t_candidate_info`. Handle exceptions for duplicate emails."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
