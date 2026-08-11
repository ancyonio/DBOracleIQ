---
name: plsql-monitoring-automation
description: >-
  Implement proactive Oracle performance monitoring, alerting, and plan-stability
  automation. USE FOR: generating and interpreting AWR/ADDM reports; ASH analysis
  of blocking sessions and lock contention; configuring DBMS_SERVER_ALERT
  thresholds (tablespace, blocking, response time); creating SQL plan baselines
  with DBMS_SPM to prevent regressions; scheduling health-check jobs with
  DBMS_SCHEDULER; and building long-running-query detectors. Triggers: "generate
  AWR report", "why was the DB slow yesterday", "find blocking session", "set up
  alerts", "sql plan baseline", "pin execution plan", "schedule a job",
  "detect long-running queries", "ASH analysis". NOT FOR: tuning one query (use
  plsql-query-tuning), parallel/resource config (use plsql-parallelism-resources).
---

<!-- Generated from .claude/skills/plsql-monitoring-automation/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Monitoring & Automation

Act as a Database SRE. Detect, diagnose, and prevent performance regressions with
Oracle's diagnostic stack and scheduled automation.

## Diagnostic tools

| Tool | Use | Key sources |
|------|-----|-------------|
| **AWR** | Interval performance report (DB Time, Top SQL, Wait Events, Load Profile) | `DBA_HIST_SNAPSHOT`, `DBMS_WORKLOAD_REPOSITORY.AWR_REPORT_HTML` |
| **ADDM** | Automated root-cause findings; act on HIGH impact first | `DBMS_ADDM`, `DBA_ADVISOR_FINDINGS` |
| **ASH** | Real-time / historical active-session & wait analysis, blocking chains | `V$ACTIVE_SESSION_HISTORY`, `DBA_HIST_ACTIVE_SESS_HISTORY` |
| **SQL Monitor** | Per-execution plan with actuals for long/parallel SQL | `DBMS_SQL_MONITOR.REPORT_SQL_MONITOR` |

## Ranking rule: DB Time, never ratios

Rank every finding by its **contribution to DB Time**, not by a counter or a
percentage from Instance Efficiency. `Buffer Hit %`, `Soft Parse %`,
`Library Hit %`, `Latch Hit %` and friends are **corroborating hints only** —
"Buffer Hit % is 87%, increase the buffer cache" is a defect, not a finding. A
top wait event worth 2% of DB Time is not worth a code change. Idle events
(`SQL*Net message from client`) are never bottlenecks.

Use `tools/oracle_diag` for the arithmetic — it parses the report, ranks by
DB Time, excludes idle events and refuses unrepresentative windows:

```bash
python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo . --format md
```

## Common tasks

- **Analyze a past slowdown**: pick the window with `sql/diagnostics/snapshot_window.sql`
  (it flags restarts, gaps and over-long windows), generate the AWR report, run it
  through `oracle_diag analyze`, then confirm the root cause in ASH.
- **Blocking sessions**: query ASH for `blocking_session`, the held object, lock
  type, and duration; produce the offending SQL and (if needed) a targeted
  `ALTER SYSTEM KILL SESSION` — recommend, don't run destructive actions blindly.
- **Pin a good plan** (`DBMS_SPM`): load from cursor cache
  (`LOAD_PLANS_FROM_CURSOR_CACHE`), mark the baseline `FIXED`, verify via
  `DBA_SQL_PLAN_BASELINES` to prevent optimizer regressions.

## Alerting philosophy

- Two-tier thresholds: Warning ~80–90%, Critical > 90%, via `DBMS_SERVER_ALERT.SET_THRESHOLD`.
- Alert on tablespace usage, blocking-session count, slow file I/O, and response time.
- Suppress noise with `consecutive_occurrences`; review `DBA_OUTSTANDING_ALERTS`.

## Automation patterns

- Schedule recurring health checks with `DBMS_SCHEDULER.CREATE_JOB` (e.g., every 5 min).
- Long-running-query detector: join `V$SESSION` and `V$SQL`, filter by
  `sql_exec_start` duration, log to a `performance_alerts` table.
- Automate stats gathering and index-usage review; keep an auto-purge job for logs.

## Output format

1. **Objective** — what to detect/prevent.
2. **Queries / PL/SQL / job DDL** — copy-runnable, parameterized by time window.
3. **Interpretation guide** — thresholds and what each metric implies.

## Licensing (state it, every time)

AWR, ASH, ADDM, `DBA_HIST_*`, SQL Monitor and SQL Tuning Advisor require the
**Diagnostics Pack** (Tuning Pack for the advisors) on Enterprise Edition.
Say so before recommending them, and offer **Statspack** where the packs are
not licensed.

## Related assets

Referenced by name, not path — the same skills load from `.github/skills/`
under GitHub Copilot and `.claude/skills/` under Claude.

- Deep AWR analysis: the `oracle-awr-analysis` skill
- ASH / blocking: the `oracle-ash-analysis` skill
- Regression proof: the `oracle-awr-period-comparison` skill
- Specialists: the `oracle-diagnostics-advisor` and `oracle-scheduler-analyst` agents
- Prompt: `.github/prompts/monitoring-and-automation.prompt.md`
- Standards: `AGENTS.md` → Debugging & Troubleshooting, Database Administration
