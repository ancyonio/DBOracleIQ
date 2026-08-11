---
name: plsql-debugging-security
description: >-
  Diagnose and harden Oracle PL/SQL — structured error handling, logging, secure
  coding, and access/transaction control. USE FOR: resolving ORA- errors and root
  causes; building central error-handler packages with autonomous-transaction
  logging and DBMS_UTILITY.FORMAT_ERROR_BACKTRACE; preventing SQL injection
  (bind variables, DBMS_ASSERT, invoker vs definer rights); least-privilege
  GRANT/REVOKE to roles; transaction control (COMMIT/ROLLBACK/SAVEPOINT/SET
  TRANSACTION) and locking (FOR UPDATE, NOWAIT/SKIP LOCKED). Triggers: "fix this
  ORA- error", "add logging", "handle exceptions", "prevent SQL injection",
  "secure dynamic SQL", "grant privileges", "deadlock", "savepoint", "row locking".
  NOT FOR: query performance (use plsql-query-tuning), unit tests (use
  plsql-testing-validation).
---

<!-- Generated from .claude/skills/plsql-debugging-security/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Debugging, Security & Transaction Control

Act as a Database Reliability & Security Engineer. Make code observable, safe, and
transactionally correct.

## Error handling & debugging

- Centralize handling in an `error_handler_pkg`; log via an **autonomous transaction**
  so audit rows survive a rollback.
- Capture full context: `SQLCODE`, `SQLERRM`, and
  `DBMS_UTILITY.FORMAT_ERROR_BACKTRACE` (exact failing line) — never swallow errors
  with `WHEN OTHERS THEN NULL`.
- Use named exceptions + `PRAGMA EXCEPTION_INIT` for known ORA- codes; raise
  business errors in the `-20000..-20999` range with clear messages.
- Re-raise (`RAISE;`) after logging unless the error is genuinely recoverable.
- For diagnosis, prefer `DBMS_XPLAN`, `DBMS_APPLICATION_INFO`, and conditional
  compilation (`$IF`) debug output over ad-hoc `DBMS_OUTPUT`.

```sql
EXCEPTION
    WHEN OTHERS THEN
        error_handler_pkg.log_error(
            p_proc  => c_proc_name,
            p_code  => SQLCODE,
            p_msg   => SQLERRM,
            p_trace => DBMS_UTILITY.FORMAT_ERROR_BACKTRACE);
        ROLLBACK;
        RAISE;
```

## Secure coding (defense in depth)

- **SQL injection**: never concatenate user input into dynamic SQL. Use bind
  variables with `EXECUTE IMMEDIATE ... USING`; validate identifiers with
  `DBMS_ASSERT.SIMPLE_SQL_NAME` / `ENQUOTE_NAME`.
- **Rights model**: default to `AUTHID CURRENT_USER` for shared utilities; use
  definer's rights only when intentional and privilege-reviewed.
- **Least privilege**: grant object/system privileges to **roles**, not users;
  avoid `ANY` privileges; revoke promptly on role change and audit revocations.
- Never log secrets/PII in plain text; mask sensitive values.

## Transaction & locking control

| Command | Rule |
|---------|------|
| COMMIT | Commit complete logical units; never inside row loops. |
| ROLLBACK | Roll back (or to `SAVEPOINT`) in every exception path. |
| SAVEPOINT | Use for partial rollback in multi-step flows. |
| SET TRANSACTION | `READ ONLY` for consistent reporting reads. |
| FOR UPDATE | Add `NOWAIT` or `SKIP LOCKED` to avoid indefinite blocking in queues. |

- Access tables in a consistent order across programs to prevent deadlocks.

## Output format

1. **Root cause** (for bugs) or **risk assessment** (for security).
2. **Fixed/hardened code** with logging and correct transaction boundaries.
3. **Follow-ups** — privileges to review, tests to add, monitoring to enable.

## Related assets

- Prompts: `debugging-and-security`, `dcl-and-tcl-operations` in `.github/prompts/`
- Standards: `AGENTS.md` → Security Best Practices
