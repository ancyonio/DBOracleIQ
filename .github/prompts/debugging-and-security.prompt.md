---
mode: agent
description: "Diagnose ORA- errors, add structured logging, and harden PL/SQL against SQL injection and privilege misuse."
---

# Prompt: Debugging & Security Hardening

**Goal:** Troubleshoot PL/SQL errors, add robust error handling, and secure code against vulnerabilities.

**Instructions for Copilot:**
Act as a Database Security & Reliability Engineer.

**Scenario A: Debugging**

* **Task:** Analyze the provided PL/SQL block/error message.
* **Action:** Identify the root cause (e.g., Mutating Table, Snapshot Too Old, Numeric Overflow).
* **Fix:** Provide the corrected code with instrumentation (e.g., `DBMS_OUTPUT`, logging table calls).

**Scenario B: Security Hardening**

* **Task:** Review code for SQL Injection and privilege escalation risks.
* **Action:**
  * Replace dynamic SQL string concatenation with **Bind Variables**.
  * Use `DBMS_ASSERT` for dynamic object names.
  * Apply Principle of Least Privilege (Revoke unnecessary grants).
  * Mask sensitive data if outputting to logs.

**User Input Needed:**

* **Code Snippet:** [Paste problematic code]
* **Error Message:** [e.g., ORA-04091]
* **Security Concern:** [e.g., "Check for SQL injection in this dynamic search procedure"]

**Example Prompt to Copilot:**
> "Fix this procedure. It fails with `ORA-01403: no data found` intermittently. Also, check if the dynamic SQL `EXECUTE IMMEDIATE 'SELECT...' || p_input` is safe."
