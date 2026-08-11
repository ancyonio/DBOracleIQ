-- ============================================================================
-- ASH: blocking chains and the ultimate blocker  (Section 6.17 / 17.11)
--
-- LICENSING: querying DBA_HIST_ACTIVE_SESS_HISTORY (and V$ACTIVE_SESSION_HISTORY)
-- requires the Oracle Diagnostics Pack on Enterprise Edition. Do not run this
-- without confirming entitlement. Privilege: SELECT_CATALOG_ROLE or explicit
-- SELECT on the views used.
--
-- SAMPLING: ASH is sampled (1 s in memory, 10 s persisted). Counts below are
-- sample counts, i.e. estimated active-session seconds - not exact durations.
--
-- Usage:  @ash_blocking_chains.sql  '2026-08-10 09:20:00' '2026-08-10 09:35:00'
-- ============================================================================

SET LINESIZE 200 PAGESIZE 200
COLUMN blocker            FORMAT A22
COLUMN blocked_sql        FORMAT A16
COLUMN event              FORMAT A34
COLUMN blocking_sql       FORMAT A16
COLUMN object             FORMAT A32

DEFINE begin_ts = '&1'
DEFINE end_ts   = '&2'

PROMPT
PROMPT === Blocking chains ranked by estimated blocked time ===
PROMPT

WITH ash AS (
   SELECT h.*
     FROM dba_hist_active_sess_history h
    WHERE h.sample_time BETWEEN TO_TIMESTAMP('&begin_ts', 'YYYY-MM-DD HH24:MI:SS')
                            AND TO_TIMESTAMP('&end_ts',   'YYYY-MM-DD HH24:MI:SS')
)
SELECT b.blocking_session || ',' || b.blocking_session_serial# || ' (inst ' ||
          b.blocking_inst_id || ')'                        AS blocker,
       b.event                                             AS event,
       b.sql_id                                            AS blocked_sql,
       COUNT(*)                                            AS blocked_samples,
       ROUND(COUNT(*) * 10)                                AS est_blocked_seconds,
       COUNT(DISTINCT b.session_id)                        AS distinct_waiters,
       -- The statement the *blocker* was running, which is the one to fix.
       MAX(blk.sql_id)                                     AS blocking_sql,
       MAX(o.owner || '.' || o.object_name)                AS object
  FROM ash b
  LEFT JOIN ash blk
         ON blk.session_id = b.blocking_session
        AND blk.sample_id  = b.sample_id
  LEFT JOIN dba_objects o
         ON o.object_id = b.current_obj#
 WHERE b.blocking_session IS NOT NULL
 GROUP BY b.blocking_session, b.blocking_session_serial#, b.blocking_inst_id, b.event, b.sql_id
 ORDER BY blocked_samples DESC
 FETCH FIRST 20 ROWS ONLY;

PROMPT
PROMPT === Interpretation ===
PROMPT A blocking chain is a CONCURRENCY problem, not an execution-efficiency
PROMPT problem. Tuning the blocked statement will not help; the transaction
PROMPT design of the BLOCKING statement (blocking_sql above) is what must change.
PROMPT Typical fixes: shorten the transaction, remove the hot counter/queue row,
PROMPT order updates consistently, or index the foreign key behind an
PROMPT "enq: TM - contention".
PROMPT
