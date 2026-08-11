# Diagnostics SQL

Copy-runnable scripts for the evidence the AWR toolchain cannot get from a
report file alone. They are inputs to the analysis, not fixes.

| Script | Answers | Section |
|---|---|---|
| `ash_spike_isolation.sql` | Which minutes inside an AWR window actually hurt, and what burned the time (event → SQL_ID → plan line → module) | 17.11 |
| `ash_blocking_chains.sql` | Who blocked whom, and which statement the *blocker* was running | 6.17 / 17.11 |
| `awr_sql_regression.sql` | Did the database get slower, or did the workload get bigger? Per-execution deltas plus `PLAN_HASH_VALUE` changes | 17.13 |
| `snapshot_window.sql` | Which snapshot IDs bracket a problem period, and whether that window is usable | 17.3 |

## Licensing — read before running

`DBA_HIST_*`, `V$ACTIVE_SESSION_HISTORY`, AWR, ASH, ADDM, SQL Monitor and SQL
Tuning Advisor all require the Oracle **Diagnostics Pack** (Tuning Pack for the
tuning advisors) on Enterprise Edition. Every script states this in its header.
Confirm entitlement before running any of them. Where the packs are not
licensed, use **Statspack** (`spreport.sql`) and the `V$` views.

Privileges: `SELECT_CATALOG_ROLE`, or explicit `SELECT` on the views used;
`ADVISOR` for tuning advisors.

## Sampling caveat

ASH is sampled — 1 second in `V$ACTIVE_SESSION_HISTORY`, 10 seconds in
`DBA_HIST_ACTIVE_SESS_HISTORY`. Sample counts estimate active-session time;
they do not measure it. A short stall can be missed entirely. Corroborate
sub-second effects with SQL Monitor or a 10046 trace.

## Feeding the output back in

These scripts produce evidence; `tools/oracle_diag` ranks and correlates it.
Save an AWR/ASH report next to the code and run:

```bash
python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo . --format md
python -m oracle_diag ash     ashrpt_1_48120_48121.html
```
