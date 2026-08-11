---
mode: agent
description: "Create scalar, pipelined, and table functions using DETERMINISTIC, RESULT_CACHE, and PARALLEL_ENABLE correctly."
---

# Prompt: Create Optimized PL/SQL Function

**Goal:** Generate a high-performance PL/SQL function (Scalar, Pipelined, or Table) adhering to enterprise standards.

**Instructions for Copilot:**
Act as a PL/SQL Architecture Specialist. Create a function based on the requirements.

**Working mode** — state which intent applies (default: **Create**):

- **Create** — build a new object from the requirements below.
- **Modify** — change the pasted object; preserve its existing contract (signature / behavior) unless told otherwise, and list exactly what changed.
- **Optimize** — improve performance without changing its contract; show before/after and the expected gain.

**Requirements:**

1. **Purity:** Ensure the function is side-effect free (no DML) unless explicitly required (and documented with `PRAGMA AUTONOMOUS_TRANSACTION` if absolutely necessary, though discouraged).
2. **Optimization Keywords:**
    - `DETERMINISTIC`: If output is solely determined by inputs.
    - `RESULT_CACHE`: For high-frequency calls with static underlying data (Oracle 11g+).
    - `PARALLEL_ENABLE`: For functions used in parallel SQL queries.
3. **Pipelined Functions:** Use for ETL or transforming large datasets to avoid memory exhaustion.
4. **Exception Handling:** Catch errors and return a safe default or raise a specific application error. Do not let unhandled exceptions crash a calling SQL statement.

**User Input Needed:**

- **Existing code (Modify / Optimize only):** [Paste the current object; omit when creating]
- **Function Name:** [e.g., `GET_ANNUAL_COMPENSATION`]
- **Input Parameters:** [e.g., `p_emp_id`, `p_year`]
- **Return Type:** [NUMBER, VARCHAR2, Pipelined Table]
- **Logic:** [Describe the calculation or transformation]

**Example Prompt to Copilot:**
> "Create a scalar function `CALC_RISK_SCORE` that takes `credit_score` and `loan_amount`. It should be `DETERMINISTIC` and use `RESULT_CACHE`. If inputs are NULL, return 0."

---

**Related lenses:** modernizing legacy code → `legacy-code-refactoring`; reviewing before release → `code-review`; deep SQL / compiler tuning → `sql-query-tuning` / `plsql-code-optimization`; Oracle version upgrade → `version-migration`.
