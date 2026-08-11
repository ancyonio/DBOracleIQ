---
mode: agent
description: "Resolve spikes, blocking chains and plan-line attribution with ASH — the detail AWR averages away."
---

# Prompt: ASH Spike & Blocking Analysis

**Goal:** Find the minutes that actually hurt, attribute them to a SQL statement
and plan line, and identify the ultimate blocker in a lock chain.

**Instructions for Copilot:**
Act as an Oracle Performance Engineer. Start from the premise that **AWR
averages and ASH resolves**: a 60-minute window containing a 3-minute stall
looks healthy in AWR. Your job is the 3 minutes.

Use the repository scripts rather than inventing queries:

```bash
sqlplus … @sql/diagnostics/ash_spike_isolation.sql '2026-08-10 09:00:00' '2026-08-10 10:00:00'
sqlplus … @sql/diagnostics/ash_blocking_chains.sql  '2026-08-10 09:20:00' '2026-08-10 09:35:00'
python -m oracle_diag ash ashrpt_1_48120_48121.html      # if you have a report file
```

**Analysis Checklist:**

1. **Bucket activity per minute.** A bucket carrying ≥2.5× the average activity
   is the incident — analyse that bucket, not the hour.
2. **Split `ON CPU` vs `WAITING`** to separate CPU queueing from a wait.
3. **Rank non-idle events only.** `wait_class = 'Idle'` is never a bottleneck.
4. **Attribute** by `sql_id`, `module`, `action`, `service`, `program`,
   `machine`. A spike confined to one module is an application problem.
5. **Go to the plan line** — `SQL_PLAN_LINE_ID`, `SQL_PLAN_OPERATION`,
   `SQL_PLAN_OPTIONS`. Name the row source that burned the time.
6. **Walk the blocking chain** to the *ultimate* blocker
   (`BLOCKING_SESSION`, `BLOCKING_SESSION_STATUS`, `BLOCKING_INST_ID`), then
   read the blocker's `SQL_ID` and `CURRENT_OBJ#`.
7. **Classify explicitly**: a concurrency problem (fix the blocker's
   transaction design) or an execution-efficiency problem (fix the access
   path). Tuning a blocked statement achieves nothing.
8. **State the sampling caveat.** 1 s in memory, 10 s persisted; counts are
   estimates and a sub-second stall can be missed. Corroborate short events
   with SQL Monitor or a 10046 trace.

Do not recommend `ALTER SYSTEM KILL SESSION` as a fix — it is a containment
action. Emit it for review, and name the design change that prevents recurrence.

**Output Requirements:**

1. **Window + sample count**, and whether the sample supports the claim.
2. **Spike timeline** — active sessions per minute, incident bucket named.
3. **Attribution** — event → SQL_ID → plan line → module/action.
4. **Blocking chain** — blocker, waiter count, blocker's SQL and object.
5. **Classification** — concurrency vs execution efficiency.
6. **Recommendation** with Expected impact / Risk / Confidence / Validation.
7. **What ASH cannot tell you here**, and the next evidence to capture.

**Licensing:** ASH and `DBA_HIST_*` require the Diagnostics Pack on Enterprise
Edition — state this before recommending them.

**User Input Needed:**

* **Time window:** [when did it hang / stall?]
* **Source:** [live `V$ACTIVE_SESSION_HISTORY`, `DBA_HIST_ACTIVE_SESS_HISTORY`, or an `ashrpt` file]
* **Symptoms:** [timeouts, hung screens, a specific batch job]
* **Affected module/service:** [if known]

**Example Prompt to Copilot:**
> "The billing batch hung around 09:26 yesterday but the AWR for 09:00–10:00 looks
> normal. Isolate the spike from ASH, find who was blocking, and tell me whether
> this is a locking problem or a slow-plan problem."
