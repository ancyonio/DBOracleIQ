-- ============================================================================
-- ASH: spike isolation inside an AWR window  (Section 17.11)
--
-- AWR averages; ASH resolves. Use this when an AWR window looks unremarkable
-- but users reported a stall: it finds the minutes that actually hurt, then
-- attributes them by wait event, SQL_ID and plan line.
--
-- LICENSING: Diagnostics Pack required (DBA_HIST_ACTIVE_SESS_HISTORY).
-- SAMPLING: 10 s persisted samples; each sample ~= 10 active-session seconds.
--
-- Usage:  @ash_spike_isolation.sql '2026-08-10 09:00:00' '2026-08-10 10:00:00'
-- ============================================================================

SET LINESIZE 200 PAGESIZE 300
COLUMN minute        FORMAT A17
COLUMN event         FORMAT A38
COLUMN wait_class    FORMAT A14
COLUMN sql_id        FORMAT A16
COLUMN plan_step     FORMAT A38

DEFINE begin_ts = '&1'
DEFINE end_ts   = '&2'

PROMPT
PROMPT === 1. Average Active Sessions per minute (find the spike) ===
PROMPT

SELECT TO_CHAR(TRUNC(sample_time, 'MI'), 'YYYY-MM-DD HH24:MI') AS minute,
       ROUND(COUNT(*) * 10 / 60, 2)                            AS avg_active_sessions,
       COUNT(DISTINCT session_id)                              AS distinct_sessions,
       SUM(CASE WHEN session_state = 'ON CPU' THEN 1 ELSE 0 END) AS on_cpu_samples,
       SUM(CASE WHEN session_state = 'WAITING' THEN 1 ELSE 0 END) AS waiting_samples
  FROM dba_hist_active_sess_history
 WHERE sample_time BETWEEN TO_TIMESTAMP('&begin_ts', 'YYYY-MM-DD HH24:MI:SS')
                       AND TO_TIMESTAMP('&end_ts',   'YYYY-MM-DD HH24:MI:SS')
 GROUP BY TRUNC(sample_time, 'MI')
 ORDER BY 1;

PROMPT
PROMPT === 2. Where the time went, by event (idle events excluded) ===
PROMPT

SELECT NVL(h.event, 'CPU + Wait for CPU')          AS event,
       NVL(h.wait_class, 'CPU')                    AS wait_class,
       COUNT(*)                                    AS samples,
       ROUND(100 * RATIO_TO_REPORT(COUNT(*)) OVER (), 1) AS pct_activity
  FROM dba_hist_active_sess_history h
 WHERE h.sample_time BETWEEN TO_TIMESTAMP('&begin_ts', 'YYYY-MM-DD HH24:MI:SS')
                         AND TO_TIMESTAMP('&end_ts',   'YYYY-MM-DD HH24:MI:SS')
   AND (h.wait_class IS NULL OR h.wait_class <> 'Idle')   -- idle is never a bottleneck
 GROUP BY h.event, h.wait_class
 ORDER BY samples DESC
 FETCH FIRST 15 ROWS ONLY;

PROMPT
PROMPT === 3. Attribution by SQL_ID, and the expensive plan line within it ===
PROMPT

SELECT h.sql_id,
       h.sql_plan_hash_value                                        AS plan_hash,
       h.sql_plan_line_id || ' ' || h.sql_plan_operation || ' ' ||
          NVL(h.sql_plan_options, ' ')                              AS plan_step,
       NVL(h.event, 'CPU + Wait for CPU')                           AS event,
       COUNT(*)                                                     AS samples,
       ROUND(100 * RATIO_TO_REPORT(COUNT(*)) OVER (), 1)            AS pct_activity
  FROM dba_hist_active_sess_history h
 WHERE h.sample_time BETWEEN TO_TIMESTAMP('&begin_ts', 'YYYY-MM-DD HH24:MI:SS')
                         AND TO_TIMESTAMP('&end_ts',   'YYYY-MM-DD HH24:MI:SS')
   AND (h.wait_class IS NULL OR h.wait_class <> 'Idle')
   AND h.sql_id IS NOT NULL
 GROUP BY h.sql_id, h.sql_plan_hash_value, h.sql_plan_line_id,
          h.sql_plan_operation, h.sql_plan_options, h.event
 ORDER BY samples DESC
 FETCH FIRST 20 ROWS ONLY;

PROMPT
PROMPT === 4. Attribution by module / action / service ===
PROMPT

SELECT NVL(module, '(none)')  AS module,
       NVL(action, '(none)')  AS action,
       NVL(service_hash, 0)   AS service_hash,
       COUNT(*)               AS samples
  FROM dba_hist_active_sess_history
 WHERE sample_time BETWEEN TO_TIMESTAMP('&begin_ts', 'YYYY-MM-DD HH24:MI:SS')
                       AND TO_TIMESTAMP('&end_ts',   'YYYY-MM-DD HH24:MI:SS')
   AND (wait_class IS NULL OR wait_class <> 'Idle')
 GROUP BY module, action, service_hash
 ORDER BY samples DESC
 FETCH FIRST 15 ROWS ONLY;

PROMPT
PROMPT === Caveat ===
PROMPT ASH is a sample. A quiet minute here does not prove nothing happened -
PROMPT it proves nothing was active at the sample instants. Corroborate a
PROMPT sub-second stall with SQL Monitor or a 10046 trace.
PROMPT
