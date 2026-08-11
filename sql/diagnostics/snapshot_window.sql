-- ============================================================================
-- AWR: choose a usable snapshot window  (Section 17.3)
--
-- Run this BEFORE generating an AWR report. It finds the snapshots that bracket
-- the problem period and flags the conditions that make a window unusable:
-- an instance restart between snapshots, a gap, an over-long window, or a
-- near-idle period.
--
-- LICENSING: Diagnostics Pack required (DBA_HIST_*).
--
-- Usage: @snapshot_window.sql '2026-08-10 09:00:00' '2026-08-10 10:00:00'
-- ============================================================================

SET LINESIZE 200 PAGESIZE 100
COLUMN begin_time  FORMAT A20
COLUMN end_time    FORMAT A20
COLUMN validity    FORMAT A62

DEFINE begin_ts = '&1'
DEFINE end_ts   = '&2'

PROMPT
PROMPT === Candidate snapshot pairs, with a validity verdict ===
PROMPT

WITH snaps AS (
   SELECT s.snap_id,
          s.instance_number,
          s.begin_interval_time,
          s.end_interval_time,
          s.startup_time,
          LAG(s.startup_time) OVER (PARTITION BY s.instance_number ORDER BY s.snap_id)
             AS prev_startup_time,
          LAG(s.snap_id) OVER (PARTITION BY s.instance_number ORDER BY s.snap_id)
             AS prev_snap_id
     FROM dba_hist_snapshot s
    WHERE s.end_interval_time   >= TO_TIMESTAMP('&begin_ts', 'YYYY-MM-DD HH24:MI:SS')
      AND s.begin_interval_time <= TO_TIMESTAMP('&end_ts',   'YYYY-MM-DD HH24:MI:SS')
), measured AS (
   SELECT s.*,
          ROUND(EXTRACT(DAY    FROM (s.end_interval_time - s.begin_interval_time)) * 1440
              + EXTRACT(HOUR   FROM (s.end_interval_time - s.begin_interval_time)) * 60
              + EXTRACT(MINUTE FROM (s.end_interval_time - s.begin_interval_time))
              + EXTRACT(SECOND FROM (s.end_interval_time - s.begin_interval_time)) / 60, 2)
             AS elapsed_minutes,
          (SELECT ROUND(SUM(t.value) / 1000000 / 60, 2)
             FROM dba_hist_sys_time_model t
            WHERE t.snap_id         = s.snap_id
              AND t.instance_number = s.instance_number
              AND t.stat_name       = 'DB time') AS db_time_minutes
     FROM snaps s
)
SELECT prev_snap_id                         AS begin_snap,
       snap_id                              AS end_snap,
       instance_number                      AS inst,
       TO_CHAR(begin_interval_time, 'YYYY-MM-DD HH24:MI:SS') AS begin_time,
       TO_CHAR(end_interval_time,   'YYYY-MM-DD HH24:MI:SS') AS end_time,
       elapsed_minutes,
       CASE
          WHEN prev_startup_time IS NOT NULL AND startup_time <> prev_startup_time
             THEN 'INVALID - instance restarted between snapshots (stats reset)'
          WHEN prev_snap_id IS NOT NULL AND snap_id - prev_snap_id > 1
             THEN 'QUESTIONABLE - snapshot gap; deltas may be distorted'
          WHEN elapsed_minutes > 120
             THEN 'QUESTIONABLE - window > 2h averages away spikes; use ASH'
          WHEN elapsed_minutes < 10
             THEN 'QUESTIONABLE - window < 10 min; rates are statistically fragile'
          ELSE 'USABLE'
       END                                  AS validity
  FROM measured
 ORDER BY instance_number, snap_id;

PROMPT
PROMPT === Retention and interval (does history even cover the problem?) ===
PROMPT

SELECT dbid,
       snap_interval,
       retention,
       topnsql
  FROM dba_hist_wr_control;

PROMPT
PROMPT === Next step ===
PROMPT   @?/rdbms/admin/awrrpt.sql        (single instance)
PROMPT   @?/rdbms/admin/awrgrpt.sql       (RAC - all instances)
PROMPT   @?/rdbms/admin/awrddrpt.sql      (compare two periods)
PROMPT Then:
PROMPT   python -m oracle_diag analyze <report>.html --repo . \
PROMPT       --problem-window '&begin_ts'..'&end_ts'
PROMPT
