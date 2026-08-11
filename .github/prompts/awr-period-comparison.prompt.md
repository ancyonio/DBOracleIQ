---
mode: agent
description: "Compare a baseline and current AWR period per execution to separate a real regression from workload growth, and prove an optimisation worked."
---

# Prompt: AWR Period Comparison & Regression Proof

**Goal:** Answer one question correctly — *did the database get slower, or did
the workload get bigger?* — and produce before/after proof for a change.

**Instructions for Copilot:**
Act as an Application DBA. Never declare a regression from totals. Normalise
**per execution** and **per second** first; a statement whose total elapsed time
doubled while its executions doubled has not regressed, its callers changed.

```bash
python -m oracle_diag compare baseline.html current.html --repo .
# or against the database:
sqlplus … @sql/diagnostics/awr_sql_regression.sql 48120 48121 48360 48361
```

**Analysis Checklist:**

1. **Compare workload volume first** — executions, user calls and transactions
   per second. If DB Time grew in proportion, this is workload growth. Say so
   and stop; do not "tune" anything.
2. **Then compare per-execution cost** — `Elapsed/Exec`, `Gets/Exec`,
   `Rows/Exec`. Only a rise here is a regression.
3. **Check `PLAN_HASH_VALUE` for the same `SQL_ID`.** A change is the strongest
   regression signal and routes to SQL Plan Management.
4. **Cost up, gets up** → more work per call: data growth or stale statistics.
   **Cost up, gets flat** → contention or I/O latency; confirm with ASH for the
   same period rather than guessing.
5. **Diff the parameters** between windows. A changed `optimizer_*` parameter is
   a common cause of a "sudden" regression.
6. **Confirm the two windows are comparable** — same time of day, same batch
   calendar, no instance restart, similar length. If they are not, say so.

**Remediation for a confirmed plan regression:**

Load the known-good plan and pin it, then fix the underlying cause:

```sql
DECLARE n PLS_INTEGER;
BEGIN
   n := DBMS_SPM.LOAD_PLANS_FROM_AWR(begin_snap => &b_begin, end_snap => &b_end,
                                     basic_filter => q'[sql_id = '&sql_id']');
END;
/
```

SQL Plan Baseline / Profile / Patch changes are **HIGH risk**: DBA approval, a
change window and a rollback plan are mandatory. A baseline stabilises; it does
not fix. SQL Profiles and SQL Tuning Advisor additionally require the Tuning Pack.

**Output Requirements:**

1. **Headline verdict** — regression | workload growth | improvement.
2. **Window comparison** — DB Time, AAS, elapsed, workload volume per second.
3. **Per-execution SQL deltas** with plan-change flags and a verdict per
   statement (REGRESSED / IMPROVED / WORKLOAD-GROWTH / NEW / GONE / UNCHANGED).
4. **Parameter differences.**
5. **Regression findings** with Evidence / Expected impact / Risk / Confidence /
   Validation, and human-approval flags where required.
6. **Comparability caveats** — anything that weakens the comparison.

**User Input Needed:**

* **Baseline AWR:** [file path or snapshot range]
* **Current AWR:** [file path or snapshot range]
* **What changed between them:** [deployment, data load, patch, parameter change]
* **Repository root:** [for code correlation]

**Example Prompt to Copilot:**
> "Compare `awr_before.html` with `awr_after.html`. We deployed the FORALL rewrite
> of PKG_BILLING on the 15th. Prove whether it worked, and flag anything that
> regressed."
