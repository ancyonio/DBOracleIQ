---
mode: agent
description: "Analyze AWR/ADDM/ASH, configure alerts, manage SQL plan baselines, and schedule automated health checks."
---

# Prompt: Monitoring & Automation

**Goal:** Implement comprehensive database monitoring, alerting, and automated performance analysis using AWR, ADDM, ASH, and custom scripts.

**Instructions for Copilot:**
Act as a Database Site Reliability Engineer (SRE) specializing in proactive monitoring and automation.

**Key Concepts & Standards:**

1. **AWR (Automatic Workload Repository):**
    * Generate reports for time ranges with performance issues.
    * Focus on: DB Time, Top SQL, Wait Events, Load Profile.
    * Target metrics: Buffer cache hit > 95%, soft parse > 90%.

2. **ADDM (Automatic Database Diagnostic Monitor):**
    * Use for automated root cause analysis.
    * Review findings with "HIGH" impact first.
    * Implement recommendations in dev/test before production.

3. **ASH (Active Session History):**
    * Real-time analysis of active sessions and waits.
    * Identify blocking sessions and lock contention.
    * Track SQL_ID wait patterns for specific time windows.

4. **Alerting Philosophy:**
    * Set thresholds at Warning (80-90%) and Critical (>90%).
    * Alert on: Tablespace usage, slow SQL, blocking sessions, response time.
    * Avoid alert fatigue: Use consecutive_occurrences to filter noise.

---

## Scenario A: Generate AWR Report for Performance Issue

**Task:** Create an AWR report to analyze a slowdown that occurred yesterday.

**Action:**

* Query `DBA_HIST_SNAPSHOT` to find snapshot IDs for the time window.
* Generate HTML AWR report using `DBMS_WORKLOAD_REPOSITORY.AWR_REPORT_HTML`.
* Analyze: Top SQL, Wait Events, Load Profile, Instance Efficiency.

**User Input Needed:**

* **Time Window:** [e.g., "Yesterday 2 PM to 4 PM"]
* **Symptom:** [e.g., "Response time increased 5x", "CPU spiked to 100%"]

**Example Prompt to Copilot:**
> "Generate an AWR report for yesterday between 2 PM and 4 PM. The application was slow and users reported timeouts. Identify the root cause."

---

## Scenario B: Setup Server Alerts

**Task:** Configure automated alerts for critical database conditions.

**Action:**

* Use `DBMS_SERVER_ALERT.SET_THRESHOLD` to define:
  * Tablespace usage > 85% (warning), > 95% (critical).
  * Blocking sessions > 5 (warning), > 10 (critical).
  * Average file read time > 20ms (warning), > 50ms (critical).
* Query `DBA_OUTSTANDING_ALERTS` to view active alerts.

**User Input Needed:**

* **Alert Types:** [Tablespace, Blocking, Response Time, etc.]
* **Thresholds:** [Custom values or use defaults]
* **Notification:** [How alerts will be consumed - monitoring tool, email, etc.]

**Example Prompt to Copilot:**
> "Set up alerts for tablespace DATA_TBS (warn at 80%, critical at 90%) and blocking sessions (critical if > 5 blocked for > 5 minutes)."

---

## Scenario C: Analyze ASH for Blocking Sessions

**Task:** Identify what caused a locking issue during peak hours.

**Action:**

* Query `V$ACTIVE_SESSION_HISTORY` or `DBA_HIST_ACTIVE_SESS_HISTORY`.
* Find blocking sessions and the SQL they were executing.
* Determine lock type, object, and wait duration.
* Provide kill session command if needed.

**User Input Needed:**

* **Time Window:** [When the issue occurred]
* **Affected Users:** [If known]

**Example Prompt to Copilot:**
> "Between 10 AM and 11 AM today, multiple users reported 'locked' errors. Use ASH to find the blocking session and the SQL that caused it."

---

## Scenario D: Create SQL Plan Baseline

**Task:** Pin the execution plan for a critical query to prevent regressions.

**Action:**

* Identify SQL_ID of the well-performing query.
* Load plan from cursor cache using `DBMS_SPM.LOAD_PLANS_FROM_CURSOR_CACHE`.
* Mark as FIXED to prevent plan changes.
* Verify baseline is used with `DBA_SQL_PLAN_BASELINES`.

**User Input Needed:**

* **SQL_ID:** [From V$SQL or AWR]
* **Plan Hash Value:** [Specific plan to baseline, or NULL for all]

**Example Prompt to Copilot:**
> "Create a SQL plan baseline for SQL_ID 'abc123xyz'. The current plan with hash value 123456789 performs well. Fix this plan to prevent optimizer changes."

---

## Scenario E: Custom Monitoring - Long-Running Queries

**Task:** Create a scheduled job to detect queries running longer than 10 minutes.

**Action:**

* Write a procedure querying `V$SESSION` joined with `V$SQL`.
* Filter by `sql_exec_start` to calculate duration.
* Log alerts to a custom table (`performance_alerts`).
* Schedule with `DBMS_SCHEDULER` to run every 5 minutes.

**User Input Needed:**

* **Threshold:** [e.g., 5 minutes, 10 minutes, 1 hour]
* **Action on Detection:** [Log, Kill, Alert]
* **Exclusions:** [Specific users or SQL patterns to ignore]

**Example Prompt to Copilot:**
> "Create a monitoring job that logs any query running longer than 10 minutes. Exclude background jobs (like 'DBMS_SCHEDULER'). Run the check every 5 minutes."

---

## Scenario F: DevOps Integration - Pre-Deployment Validation

**Task:** Validate SQL performance before deploying to production.

**Action:**

* Create a function that:
  * Explains the SQL plan.
  * Checks cost against a threshold (e.g., < 1000).
  * Counts full table scans (warn if > 2).
  * Returns PASS/FAIL/WARNING.
* Integrate into CI/CD pipeline.

**User Input Needed:**

* **Cost Threshold:** [Max acceptable cost]
* **Validation Rules:** [Full scans, Cartesian joins, etc.]

**Example Prompt to Copilot:**
> "Create a validation function for deployment scripts. Fail if query cost > 1000 or if there are more than 2 full table scans. Return detailed results."

---

## Standard Monitoring Queries

```sql
-- Check current database time breakdown
SELECT wait_class, ROUND(time_waited/1000000, 2) AS time_sec
FROM V$SYSTEM_WAIT_CLASS
WHERE wait_class != 'Idle'
ORDER BY time_waited DESC;

-- Top 10 SQL by elapsed time (last hour)
SELECT sql_id, executions, ROUND(elapsed_time/1000000, 2) AS elapsed_sec
FROM V$SQL
WHERE last_active_time > SYSDATE - 1/24
ORDER BY elapsed_time DESC
FETCH FIRST 10 ROWS ONLY;

-- Active sessions and wait events
SELECT sid, username, status, event, wait_time_micro, sql_id
FROM V$SESSION
WHERE status = 'ACTIVE' AND username IS NOT NULL;
```

---

## Best Practices

✅ **Automate AWR/ADDM Review:** Schedule weekly analysis of reports.  
✅ **Baseline Critical SQL:** Protect important query plans from regressions.  
✅ **Alert on Trends:** Not just thresholds (e.g., "response time increasing").  
✅ **Integrate with CI/CD:** Validate SQL performance before deployment.  
✅ **Document Baselines:** Capture "normal" metrics for comparison.

---

## Anti-Patterns to Avoid

❌ **Alert Fatigue:** Too many low-priority alerts.  
❌ **Ignoring AWR:** Not reviewing after performance incidents.  
❌ **No Baselines:** Can't compare "before vs after" optimization.  
❌ **Manual Monitoring Only:** No automated detection of issues.
