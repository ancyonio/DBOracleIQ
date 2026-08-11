-- ============================================================================
-- AWR: per-execution regression detection from DBA_HIST_SQLSTAT (Section 17.13)
--
-- Answers "did the database get slower, or did the workload get bigger?" by
-- normalising PER EXECUTION before declaring anything a regression, and by
-- flagging PLAN_HASH_VALUE changes for the same SQL_ID.
--
-- LICENSING: Diagnostics Pack required (DBA_HIST_*).
--
-- Usage: @awr_sql_regression.sql <baseline_begin_snap> <baseline_end_snap>
--                               <current_begin_snap>  <current_end_snap>
-- ============================================================================

SET LINESIZE 220 PAGESIZE 200
COLUMN sql_id            FORMAT A16
COLUMN verdict           FORMAT A18
COLUMN plan_change       FORMAT A28

DEFINE b_begin = '&1'
DEFINE b_end   = '&2'
DEFINE c_begin = '&3'
DEFINE c_end   = '&4'

WITH baseline AS (
   SELECT sql_id,
          SUM(executions_delta)                              AS execs,
          SUM(elapsed_time_delta)                            AS elapsed_us,
          SUM(buffer_gets_delta)                             AS gets,
          MAX(plan_hash_value)                               AS plan_hash,
          COUNT(DISTINCT plan_hash_value)                    AS plan_count
     FROM dba_hist_sqlstat
    WHERE snap_id BETWEEN &b_begin AND &b_end
    GROUP BY sql_id
   HAVING SUM(executions_delta) > 0
), current_win AS (
   SELECT sql_id,
          SUM(executions_delta)                              AS execs,
          SUM(elapsed_time_delta)                            AS elapsed_us,
          SUM(buffer_gets_delta)                             AS gets,
          MAX(plan_hash_value)                               AS plan_hash,
          COUNT(DISTINCT plan_hash_value)                    AS plan_count
     FROM dba_hist_sqlstat
    WHERE snap_id BETWEEN &c_begin AND &c_end
    GROUP BY sql_id
   HAVING SUM(executions_delta) > 0
), joined AS (
   SELECT NVL(c.sql_id, b.sql_id)                            AS sql_id,
          b.execs                                            AS base_execs,
          c.execs                                            AS curr_execs,
          ROUND(b.elapsed_us / b.execs / 1000, 2)            AS base_ms_per_exec,
          ROUND(c.elapsed_us / c.execs / 1000, 2)            AS curr_ms_per_exec,
          ROUND(b.gets / b.execs)                            AS base_gets_per_exec,
          ROUND(c.gets / c.execs)                            AS curr_gets_per_exec,
          b.plan_hash                                        AS base_plan,
          c.plan_hash                                        AS curr_plan,
          ROUND(c.elapsed_us / 1000000)                      AS curr_elapsed_s
     FROM baseline b
     FULL OUTER JOIN current_win c ON c.sql_id = b.sql_id
)
SELECT sql_id,
       base_execs, curr_execs,
       base_ms_per_exec, curr_ms_per_exec,
       CASE
          WHEN base_ms_per_exec IS NULL THEN 'NEW'
          WHEN curr_ms_per_exec IS NULL THEN 'GONE'
          WHEN curr_ms_per_exec > base_ms_per_exec * 1.25 THEN 'REGRESSED'
          WHEN curr_ms_per_exec < base_ms_per_exec * 0.75 THEN 'IMPROVED'
          WHEN curr_execs > base_execs * 1.25              THEN 'WORKLOAD-GROWTH'
          ELSE 'UNCHANGED'
       END                                                   AS verdict,
       CASE
          WHEN base_plan IS NOT NULL AND curr_plan IS NOT NULL AND base_plan <> curr_plan
             THEN base_plan || ' -> ' || curr_plan
          ELSE 'no plan change'
       END                                                   AS plan_change,
       base_gets_per_exec, curr_gets_per_exec, curr_elapsed_s
  FROM joined
 WHERE curr_elapsed_s IS NULL OR curr_elapsed_s > 10        -- ignore trivia
 ORDER BY CASE WHEN base_ms_per_exec > 0
               THEN curr_ms_per_exec / base_ms_per_exec ELSE 0 END DESC NULLS LAST
 FETCH FIRST 30 ROWS ONLY;

PROMPT
PROMPT === How to read this ===
PROMPT REGRESSED + plan change  -> plan regression. Candidate for SQL Plan
PROMPT                             Management: DBMS_SPM.LOAD_PLANS_FROM_AWR for
PROMPT                             the known-good PLAN_HASH_VALUE. HIGH risk:
PROMPT                             requires DBA approval and a rollback plan.
PROMPT REGRESSED, no plan change-> data volume, statistics, contention or I/O.
PROMPT                             Confirm with ASH for the same period.
PROMPT WORKLOAD-GROWTH          -> the database did not get slower; it was asked
PROMPT                             to do more. Do not "tune" this statement.
PROMPT
