---
name: oracle-awr-period-comparison
description: >-
  Prove whether performance actually regressed by comparing a baseline and a
  current AWR period, normalised per execution, with PLAN_HASH_VALUE change
  detection. USE FOR: "it was fine last week", before/after proof of an
  optimisation, post-deployment regression checks, awrddrpt / Compare Periods
  reports, DBA_HIST_SQLSTAT analysis, and deciding whether the database got
  slower or the workload got bigger. Triggers: "compare AWR", "awrddrpt",
  "regression", "it got slower", "before and after", "plan changed", "was my
  optimisation effective", "baseline vs current". NOT FOR: single-window
  analysis (use oracle-awr-analysis), spikes/blocking (use oracle-ash-analysis).
---

<!-- Generated from .claude/skills/oracle-awr-period-comparison/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# AWR Period Comparison & Regression Detection

One question, asked in the right order:

> **Did the database get slower, or did the workload get bigger?**

Answering it the wrong way round produces the classic waste: tuning a statement
that is simply being called three times as often.

## Tools

```bash
python -m oracle_diag compare baseline.html current.html --repo .
```

Against the database directly: `sql/diagnostics/awr_sql_regression.sql`
(per-execution deltas plus plan-hash change from `DBA_HIST_SQLSTAT`).

## Method

1. **Normalise before comparing.** Windows differ in length and load. Compare
   *per second* (Load Profile) and *per execution* (`Elapsed/Exec`,
   `Gets/Exec`), never raw totals.
2. **Compare workload volume first**: executions, user calls, transactions per
   second. If the workload grew proportionally with DB Time, there is no
   regression — say so and stop.
3. **Then compare per-execution cost.** Only a rise in per-execution cost is a
   regression.
4. **Check `PLAN_HASH_VALUE` for the same `SQL_ID`.** A change is the single
   strongest regression signal and routes straight to SQL Plan Management.
5. **When cost rose without a plan change**, look outside the plan: data volume
   growth, stale statistics, contention, I/O latency. Confirm with ASH for the
   same period — do not guess.
6. **Check parameter differences** between the windows. A changed
   `optimizer_*` parameter is a common cause of a "sudden" regression.

## Verdicts to use

| Verdict | Evidence | Correct response |
|---|---|---|
| `REGRESSED` + plan change | Elapsed/Exec up ≥25%, `PLAN_HASH_VALUE` changed | Pin the known-good plan (SPM), then fix the cause |
| `REGRESSED`, no plan change | Elapsed/Exec up, Gets/Exec up | More work per call: data growth or statistics |
| `REGRESSED`, Gets/Exec flat | Elapsed/Exec up, work unchanged | Contention or I/O — go to ASH |
| `WORKLOAD-GROWTH` | Executions up, Elapsed/Exec flat | Not a regression. Capacity/design conversation |
| `IMPROVED` | Elapsed/Exec down | This is your before/after proof |
| `NEW` / `GONE` | Present in one window only | Deployment change — check release notes |

## SQL Plan Management remediation

For a confirmed plan regression:

```sql
-- Load the known-good plan from AWR history for this SQL_ID
DECLARE
   n PLS_INTEGER;
BEGIN
   n := DBMS_SPM.LOAD_PLANS_FROM_AWR(
           begin_snap => &baseline_begin_snap,
           end_snap   => &baseline_end_snap,
           basic_filter => q'[sql_id = '&sql_id']');
END;
/
SELECT sql_handle, plan_name, enabled, accepted, fixed
  FROM dba_sql_plan_baselines WHERE sql_text LIKE '%&fragment%';
```

SQL Plan Baseline / SQL Profile / SQL Patch changes are **HIGH risk** and
require DBA approval and a rollback plan. A baseline is a stabiliser, not a
fix: correct the underlying cardinality/statistics problem, then retire it.
SQL Profiles and SQL Tuning Advisor additionally require the **Tuning Pack**.

## Before/after proof for an optimisation

This is the evidence that closes the loop from `AGENTS.md` → Change Safety:

```text
Baseline AWR (before)  →  change applied  →  Current AWR (same workload window)
Compare: DB Time, AAS, the target event's % of DB Time,
         Elapsed/Exec, Gets/Exec, user commits, PLAN_HASH_VALUE
```

State the comparison window explicitly. "It feels faster" is not a result.

## Output format

1. **Headline verdict** — regression, workload growth, or improvement.
2. **Window comparison table** — DB Time, AAS, elapsed, workload volume.
3. **Per-execution SQL deltas** with plan-change flags.
4. **Parameter differences.**
5. **Regression findings** with Risk / Confidence / Validation and the SPM
   remediation where applicable.
6. **Licensing note.**

## Related assets

- Tooling: `tools/oracle_diag` (`compare`), `sql/diagnostics/awr_sql_regression.sql`
- Prompt: `.github/prompts/awr-period-comparison.prompt.md`
- Skills: `oracle-awr-analysis`, `oracle-sql-plan-management`, `plsql-testing-validation`
