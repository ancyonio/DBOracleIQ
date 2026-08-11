---
name: oracle-ash-analysis
description: >-
  Resolve what AWR averages away: short spikes, blocking chains and plan-line
  level attribution, using ASH (V$ACTIVE_SESSION_HISTORY /
  DBA_HIST_ACTIVE_SESS_HISTORY) or an ashrpt.sql report. USE FOR: "the app
  froze for two minutes", blocking and lock waits, enq: TX contention, finding
  the ultimate blocker, attributing wait time by SQL_ID / module / action /
  service / program, identifying the expensive plan line of a statement, and
  isolating a spike inside an otherwise healthy AWR window. Triggers: "ASH
  report", "blocking session", "who is blocking", "lock contention", "the
  database hung", "spike", "active session history", "SQL_PLAN_LINE_ID". NOT
  FOR: whole-window ranking (use oracle-awr-analysis), before/after regression
  (use oracle-awr-period-comparison).
---

<!-- Generated from .claude/skills/oracle-ash-analysis/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# ASH / Blocking Analysis

**AWR averages; ASH resolves.** A 60-minute AWR window containing a 3-minute
stall usually looks unremarkable. ASH is how you find the 3 minutes.

## Tools

```bash
python -m oracle_diag ash ashrpt_1_48120_48121.html      # parse an ASH report
```

Against a live database, use the scripts in `sql/diagnostics/`:

- `ash_spike_isolation.sql` — AAS per minute, then attribution by event →
  SQL_ID → plan line → module.
- `ash_blocking_chains.sql` — blocker, waiters, and **the statement the blocker
  was running** (that is the one to fix).

## Method

1. **Find the busy minutes.** Bucket samples per minute; a bucket carrying
   ≥2.5× the average activity is the incident. Analyse *that* bucket, not the
   hour.
2. **Split ON CPU vs WAITING.** `session_state` tells you immediately whether
   the spike was CPU queueing or a wait.
3. **Rank non-idle events** in the spike bucket. Exclude `wait_class = 'Idle'`;
   idle events are never bottlenecks.
4. **Attribute.** `sql_id`, `module`, `action`, `service_hash`, `program`,
   `machine`. A spike confined to one module is an application problem, not an
   instance problem.
5. **Go to the plan line.** `SQL_PLAN_LINE_ID`, `SQL_PLAN_OPERATION`,
   `SQL_PLAN_OPTIONS` say *which row source* burned the time — far more precise
   than "this statement is slow".
6. **Resolve blocking chains.** `BLOCKING_SESSION`,
   `BLOCKING_SESSION_STATUS`, `BLOCKING_INST_ID`. Walk to the *ultimate*
   blocker. Then read the blocker's `SQL_ID` and `CURRENT_OBJ#`.

## The distinction that matters

- **Concurrency problem** (blocking, `enq: TX`, `buffer busy`): tuning the
  blocked statement changes nothing. Fix the blocker's transaction design —
  shorter transactions, no hot counter row, consistent update ordering,
  an index on the foreign key behind `enq: TM - contention`.
- **Execution-efficiency problem** (`db file sequential read`, CPU on one plan
  line): fix the access path or the cardinality estimate.

Say which one you are looking at, explicitly, before recommending anything.

## Sampling caveat (state it)

ASH samples every 1 s in memory and every 10 s in
`DBA_HIST_ACTIVE_SESS_HISTORY`. Counts estimate active-session time; they do
not measure it, and a sub-second stall can be missed entirely. Corroborate with
SQL Monitor (`DBMS_SQL_MONITOR.REPORT_SQL_MONITOR`, 12.1+) or a 10046 trace before making
a claim that rests on a short event.

## Licensing

ASH and `DBA_HIST_*` require the **Diagnostics Pack** on Enterprise Edition.
State it. Without it, `V$SESSION` sampling and Statspack are the alternatives.

## Output format

1. **Window and sample count** — and whether the sample supports the claim.
2. **Spike timeline** — AAS per minute, with the incident bucket named.
3. **Attribution** — event → SQL_ID → plan line → module.
4. **Blocking chain** — blocker, waiters, blocker's SQL, object.
5. **Classification** — concurrency vs execution efficiency.
6. **Recommendation** with Risk / Confidence / Validation.
7. **What ASH cannot tell you here.**

## Related assets

- Scripts: `sql/diagnostics/ash_spike_isolation.sql`, `ash_blocking_chains.sql`
- Prompt: `.github/prompts/ash-blocking-analysis.prompt.md`
- Skills: `oracle-awr-analysis`, `plsql-query-tuning`, `plsql-debugging-security`
