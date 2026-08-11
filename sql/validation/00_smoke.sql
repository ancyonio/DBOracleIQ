-- =============================================================================
-- Self-contained validation fixture.
-- Proves the CORRECTED patterns from AGENTS.md actually compile against a live
-- Oracle database, and that the fast-refresh materialized view is *genuinely*
-- FAST-refreshable (validated with DBMS_MVIEW.EXPLAIN_MVIEW, per review feedback).
--
-- Runs under SQLcl or SQL*Plus. Any error aborts with a non-zero exit code.
-- =============================================================================
WHENEVER SQLERROR EXIT FAILURE
SET SERVEROUTPUT ON SIZE UNLIMITED
SET ECHO OFF FEEDBACK OFF

-- MV_CAPABILITIES_TABLE holds EXPLAIN_MVIEW output; utlxmv.sql creates it.
@?/rdbms/admin/utlxmv.sql

-- Clean slate. Only "object does not exist" is tolerated (first run); every
-- other error is re-raised. A blanket WHEN OTHERS THEN NULL here would hide a
-- privilege or lock failure and make the whole fixture silently meaningless --
-- and it is the exact anti-pattern AGENTS.md forbids, so the shipped code must
-- not contain it either.
DECLARE
   e_does_not_exist EXCEPTION;
   PRAGMA EXCEPTION_INIT(e_does_not_exist, -942);   -- table or view does not exist
   e_mv_missing     EXCEPTION;
   PRAGMA EXCEPTION_INIT(e_mv_missing, -12003);     -- materialized view does not exist
   e_mvlog_missing  EXCEPTION;
   PRAGMA EXCEPTION_INIT(e_mvlog_missing, -12002);  -- no materialized view log
BEGIN
  FOR r IN (
    SELECT 'DROP MATERIALIZED VIEW mv_orders_smoke'        AS cmd FROM dual UNION ALL
    SELECT 'DROP MATERIALIZED VIEW LOG ON orders_smoke'          FROM dual UNION ALL
    SELECT 'DROP TABLE orders_smoke PURGE'                       FROM dual
  ) LOOP
    BEGIN
      EXECUTE IMMEDIATE r.cmd;
    EXCEPTION
      WHEN e_does_not_exist OR e_mv_missing OR e_mvlog_missing THEN
         NULL;   -- expected on a clean database
    END;
  END LOOP;
END;
/

-- Base table.
CREATE TABLE orders_smoke (
  order_id     NUMBER        PRIMARY KEY,
  order_date   DATE          NOT NULL,
  status       VARCHAR2(20)  NOT NULL,
  total_amount NUMBER(12,2)  NOT NULL
);

-- MV log must include every column referenced in the MV's SELECT/WHERE/GROUP BY.
CREATE MATERIALIZED VIEW LOG ON orders_smoke
  WITH ROWID, SEQUENCE (order_date, status, total_amount)
  INCLUDING NEW VALUES;

-- Fast-refresh aggregate MV: COUNT(*) present, a COUNT companion per SUM,
-- no COUNT(DISTINCT)/AVG/MIN/MAX and no volatile (SYSDATE) predicate.
CREATE MATERIALIZED VIEW mv_orders_smoke
  REFRESH FAST ON DEMAND
AS
SELECT TRUNC(order_date, 'MM')  AS order_month,
       status,
       COUNT(*)                 AS order_count,
       SUM(total_amount)        AS total_revenue,
       COUNT(total_amount)      AS cnt_total_amount
FROM   orders_smoke
GROUP BY TRUNC(order_date, 'MM'), status;

-- Prove FAST refresh is genuinely possible (do not just assert it in prose).
DELETE FROM mv_capabilities_table WHERE mvname = 'MV_ORDERS_SMOKE';
BEGIN
  DBMS_MVIEW.EXPLAIN_MVIEW('MV_ORDERS_SMOKE');
END;
/

DECLARE
  v_possible  mv_capabilities_table.possible%TYPE;
  v_msg       mv_capabilities_table.msgtxt%TYPE;
BEGIN
  SELECT possible, msgtxt
  INTO   v_possible, v_msg
  FROM   mv_capabilities_table
  WHERE  mvname = 'MV_ORDERS_SMOKE'
  AND    capability_name = 'REFRESH_FAST_AFTER_INSERT';

  IF v_possible <> 'T' THEN
    RAISE_APPLICATION_ERROR(-20001,
      'MV_ORDERS_SMOKE is NOT fast-refreshable after insert: ' || v_msg);
  END IF;
  DBMS_OUTPUT.PUT_LINE('OK: mv_orders_smoke is fast-refreshable after insert.');
END;
/

-- The corrected shared error handler must compile VALID (bare RAISE removed).
CREATE OR REPLACE PROCEDURE log_only_smoke (p_ctx IN VARCHAR2)
IS
  v_code NUMBER := SQLCODE;
  v_msg  VARCHAR2(4000) := SQLERRM;
BEGIN
  -- Logs the active exception; the caller re-raises in its own handler.
  DBMS_OUTPUT.PUT_LINE('logged: ' || p_ctx || ' / ' || v_code || ' / ' || v_msg);
END log_only_smoke;
/

DECLARE
  v_status user_objects.status%TYPE;
BEGIN
  SELECT status INTO v_status
  FROM   user_objects
  WHERE  object_name = 'LOG_ONLY_SMOKE' AND object_type = 'PROCEDURE';
  IF v_status <> 'VALID' THEN
    RAISE_APPLICATION_ERROR(-20002, 'LOG_ONLY_SMOKE did not compile VALID.');
  END IF;
  DBMS_OUTPUT.PUT_LINE('OK: log_only_smoke compiled VALID.');
END;
/

PROMPT All smoke validations passed.
