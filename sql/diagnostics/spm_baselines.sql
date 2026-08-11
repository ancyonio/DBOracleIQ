-- ============================================================================
-- SQL Plan Management: inspect before you change  (Section 17.14)
--
-- Recommending DBMS_SPM.LOAD_PLANS_FROM_AWR without first looking at the
-- baselines that already exist is how a "fix" pins the plan that was already
-- causing the problem. This script answers the questions that must precede any
-- SPM action:
--
--   1. Does this statement already have baselines, and which one is being used?
--   2. Which plans has the optimizer found, and how do they actually perform?
--   3. Is a baseline ACCEPTED but not ENABLED (i.e. quietly doing nothing)?
--   4. Is a FIXED baseline holding a plan that is now the slow one?
--
-- LICENSING: DBA_HIST_* and SQL Monitor require the Diagnostics Pack.
-- SQL Profiles and SQL Tuning Advisor additionally require the Tuning Pack.
-- SQL Plan Baselines themselves are an Enterprise Edition feature but do NOT
-- require the tuning packs.
--
-- Usage:  @spm_baselines.sql 9uxbtqnvv1rfz
-- ============================================================================

SET LINESIZE 200 PAGESIZE 200
COLUMN plan_name     FORMAT A32
COLUMN sql_handle    FORMAT A24
COLUMN origin        FORMAT A18
COLUMN flags         FORMAT A24

DEFINE sql_id = '&1'

PROMPT
PROMPT === 1. Existing baselines for this SQL_ID ===
PROMPT

SELECT b.sql_handle,
       b.plan_name,
       b.origin,
       b.enabled || '/' || b.accepted || '/' || b.fixed || '/' || b.autopurge
          AS "ENA/ACC/FIX/PURGE",
       b.created,
       b.last_executed,
       ROUND(b.elapsed_time / 1000000, 3) AS elapsed_s,
       b.buffer_gets
  FROM dba_sql_plan_baselines b
 WHERE b.signature IN (
          SELECT DISTINCT s.exact_matching_signature
            FROM dba_hist_sqlstat st
            JOIN dba_hist_sqltext t ON t.sql_id = st.sql_id AND t.dbid = st.dbid
            JOIN v$sql s            ON s.sql_id = st.sql_id
           WHERE st.sql_id = '&sql_id'
       )
    OR b.plan_name IN (SELECT sql_plan_baseline FROM v$sql WHERE sql_id = '&sql_id')
 ORDER BY b.created;

PROMPT
PROMPT === 2. Every plan this SQL_ID has actually run, with per-execution cost ===
PROMPT      (this is what decides which plan is "known good" - not its age)
PROMPT

SELECT st.plan_hash_value,
       SUM(st.executions_delta)                                    AS execs,
       ROUND(SUM(st.elapsed_time_delta) / 1000000, 2)              AS total_elapsed_s,
       ROUND(SUM(st.elapsed_time_delta)
             / NULLIF(SUM(st.executions_delta), 0) / 1000, 2)      AS ms_per_exec,
       ROUND(SUM(st.buffer_gets_delta)
             / NULLIF(SUM(st.executions_delta), 0))                AS gets_per_exec,
       MIN(sn.begin_interval_time)                                 AS first_seen,
       MAX(sn.end_interval_time)                                   AS last_seen
  FROM dba_hist_sqlstat   st
  JOIN dba_hist_snapshot  sn ON sn.snap_id = st.snap_id
                            AND sn.instance_number = st.instance_number
 WHERE st.sql_id = '&sql_id'
 GROUP BY st.plan_hash_value
 ORDER BY ms_per_exec;

PROMPT
PROMPT === 3. What the cursor cache is using right now ===
PROMPT

SELECT s.child_number,
       s.plan_hash_value,
       s.sql_plan_baseline,
       s.sql_profile,
       s.sql_patch,
       s.executions,
       ROUND(s.elapsed_time / NULLIF(s.executions, 0) / 1000, 2) AS ms_per_exec,
       s.is_bind_sensitive,
       s.is_bind_aware
  FROM v$sql s
 WHERE s.sql_id = '&sql_id'
 ORDER BY s.child_number;

PROMPT
PROMPT === Interpretation ===
PROMPT * A baseline that is ACCEPTED but not ENABLED does nothing. A baseline that
PROMPT   is ENABLED but not ACCEPTED is not used either. Both look "configured".
PROMPT * FIXED means the optimizer will not evolve past it - useful to stop a
PROMPT   regression, dangerous as a permanent state, because it also blocks the
PROMPT   better plan you have not found yet.
PROMPT * Pick the "known good" plan from section 2 by ms_per_exec and
PROMPT   gets_per_exec, not by which one ran most recently.
PROMPT * A baseline stabilises; it does not fix. Correct the statistics or
PROMPT   cardinality problem underneath, then retire it.
PROMPT
PROMPT === To load a known-good plan (review before running) ===
PROMPT   DECLARE n PLS_INTEGER; BEGIN
PROMPT      n := DBMS_SPM.LOAD_PLANS_FROM_AWR(
PROMPT              begin_snap   => <baseline_begin>,
PROMPT              end_snap     => <baseline_end>,
PROMPT              basic_filter => q'[sql_id = '&sql_id']');
PROMPT   END;
PROMPT
PROMPT HIGH risk: SQL Plan Baseline changes require DBA approval, a change
PROMPT window and a rollback plan (AGENTS.md -> Change Risk & Approval).
PROMPT
