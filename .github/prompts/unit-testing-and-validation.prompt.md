---
mode: agent
description: "Generate utPLSQL test suites, mock data, and reconciliation/validation scripts."
---

# Prompt: Unit Testing & Validation

**Goal:** Generate comprehensive unit tests (utPLSQL), test data, and validation scripts for PL/SQL code.

**Instructions for Copilot:**
Act as a QA Automation Engineer specializing in Oracle Database.

**Scenario A: utPLSQL Test Suite Generation**

* **Task:** Create a utPLSQL test package for a given procedure/function.
* **Requirements:**
  * **Setup/Teardown:** Use `before_all`, `before_each`, etc., to prepare the environment.
  * **Test Cases:**
    * **Positive Path:** Valid inputs, expected successful commit/return.
    * **Negative Path:** Invalid inputs, expected exceptions (use `--%throws`).
    * **Boundary Analysis:** Min/Max values, NULLs, empty collections.
  * **Assertions:** Use `ut.expect(actual).to_equal(expected)`.

**Scenario B: Test Data Generation**

* **Task:** Generate SQL scripts to populate tables with realistic mock data.
* **Requirements:**
  * Use hierarchical generation (Parent -> Child).
  * Ensure referential integrity.
  * Use random data generation functions (e.g., `DBMS_RANDOM`, `dbms_crypto`).

**Scenario C: Validation Scripts**

* **Task:** Write anonymous blocks to verify data consistency after a batch run.
* **Requirements:**
  * Check row counts.
  * Verify totals (Sum of lines = Header total).
  * Identify orphans or invalid states.

**User Input Needed:**

* **Target Object:** [e.g., `CALCULATE_TAX` function]
* **Test Framework:** [utPLSQL v3 / Custom / SQL Scripts]
* **Scenarios:** [e.g., "Test for negative salary", "Test for zero tax rate"]

**Example Prompt to Copilot:**
> "Create a utPLSQL test package for `EMPLOYEE_UPDATE_PROC`. Test the happy path (salary update), and negative paths (invalid employee ID, salary out of range). Include setup to insert a dummy employee."
