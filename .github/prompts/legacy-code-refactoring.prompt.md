---
mode: agent
description: "Modernize legacy PL/SQL: row-by-row to set-based/bulk, legacy joins to ANSI, and modular redesign."
---

# Prompt: Legacy Code Refactoring & Modernization

**Goal:** Modernize legacy PL/SQL code, improve performance, and align with current coding standards.

**Instructions for Copilot:**
Act as a Senior Database Architect performing a code modernization project.

**Refactoring Strategies:**

1. **Performance Modernization:**
    * Convert **Row-by-Row** processing (Slow-by-Slow) to **Bulk Processing** (`BULK COLLECT`, `FORALL`).
    * Replace `CURSOR` loops with `INSERT INTO ... SELECT` or `MERGE` where possible.
    * Replace custom lookup functions with `JOIN`s or Scalar Subquery Caching.
2. **Code Quality & Standards:**
    * Modularize monolithic procedures into Packages.
    * Rename variables to match the Enterprise Naming Convention (`v_`, `p_`, `c_`).
    * Replace `GOTO` statements with proper control structures.
    * Remove "Magic Numbers" and replace with named Constants.
3. **Feature Adoption (Oracle Version Specific):**
    * Use **ANSI Join Syntax** instead of Oracle `(+)` syntax.
    * Use `IDENTITY` columns instead of Trigger+Sequence (12c+).
    * Use `JSON` native types instead of `CLOB` (12c/21c+).

**Output Format:**

1. **Analysis:** List the "Code Smells" and performance bottlenecks found.
2. **Refactored Code:** The modernized version.
3. **Change Log:** Summary of changes made (e.g., "Converted cursor loop to FORALL").

**User Input Needed:**

* **Legacy Code:** [Paste the old code]
* **Target Version:** [e.g., Oracle 19c, 23c]
* **Specific Goal:** [e.g., "Make it faster", "Clean up the variable names"]

**Example Prompt to Copilot:**
> "Refactor this 10-year-old procedure. It uses a cursor loop to update 1 million rows and commits every 100 rows. Convert it to use `FORALL` and handle exceptions properly. Also, fix the variable naming."
