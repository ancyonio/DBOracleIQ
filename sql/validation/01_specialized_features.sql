-- ============================================================================
-- Specialized Oracle features: Text and JSON  (Section 19)
--
-- Oracle Text and Spatial were previously prompt-only claims — described in the
-- prompt library, never compiled. This fixture proves the syntax the solution
-- recommends actually works, so a reviewer can distinguish "we documented it"
-- from "we validated it".
--
-- Oracle Text (CTXSYS) and Spatial (MDSYS) are optional components. This script
-- SKIPS rather than fails when a component is absent, and says which, because a
-- silent skip is how the previous CI job came to mean nothing.
--
-- Runs against Oracle Database 23ai Free in CI.
-- ============================================================================

SET SERVEROUTPUT ON SIZE UNLIMITED
SET DEFINE OFF
WHENEVER SQLERROR EXIT FAILURE

-- ---------------------------------------------------------------------------
-- Clean slate. Only "does not exist" is tolerated.
-- ---------------------------------------------------------------------------
DECLARE
   e_no_table EXCEPTION;
   PRAGMA EXCEPTION_INIT(e_no_table, -942);
BEGIN
   FOR r IN (SELECT 'DROP TABLE docs_smoke PURGE' AS cmd FROM dual) LOOP
      BEGIN
         EXECUTE IMMEDIATE r.cmd;
      EXCEPTION
         WHEN e_no_table THEN NULL;
      END;
   END LOOP;
END;
/

CREATE TABLE docs_smoke (
   doc_id    NUMBER(10)     NOT NULL,
   title     VARCHAR2(200)  NOT NULL,
   body      CLOB,
   meta      VARCHAR2(4000),
   CONSTRAINT pk_docs_smoke PRIMARY KEY (doc_id),
   CONSTRAINT ck_docs_smoke_meta CHECK (meta IS JSON)
);

INSERT INTO docs_smoke (doc_id, title, body, meta) VALUES
   (1, 'Oracle bulk processing',
       'Use BULK COLLECT with a LIMIT clause and FORALL to reduce context switches.',
       '{"tags":["plsql","performance"],"reviewed":true}');
INSERT INTO docs_smoke (doc_id, title, body, meta) VALUES
   (2, 'Partition pruning',
       'Partition pruning removes partitions from the plan when the predicate allows it.',
       '{"tags":["sql","partitioning"],"reviewed":false}');
COMMIT;

-- ---------------------------------------------------------------------------
-- JSON: validated on every supported release (12.1+), no optional component.
-- ---------------------------------------------------------------------------
DECLARE
   l_tag   VARCHAR2(100);
   l_count PLS_INTEGER;
BEGIN
   SELECT JSON_VALUE(meta, '$.tags[0]') INTO l_tag
     FROM docs_smoke WHERE doc_id = 1;
   IF l_tag <> 'plsql' THEN
      RAISE_APPLICATION_ERROR(-20010, 'JSON_VALUE returned ' || l_tag);
   END IF;

   SELECT COUNT(*) INTO l_count
     FROM docs_smoke d,
          JSON_TABLE(d.meta, '$.tags[*]' COLUMNS (tag VARCHAR2(40) PATH '$')) jt
    WHERE jt.tag = 'performance';
   IF l_count <> 1 THEN
      RAISE_APPLICATION_ERROR(-20011, 'JSON_TABLE matched ' || l_count || ' row(s)');
   END IF;

   DBMS_OUTPUT.PUT_LINE('JSON:    OK (JSON_VALUE, JSON_TABLE, IS JSON constraint)');
END;
/

-- ---------------------------------------------------------------------------
-- Oracle Text: skip loudly if CTXSYS is not installed.
-- ---------------------------------------------------------------------------
DECLARE
   l_installed PLS_INTEGER;
   l_hits      PLS_INTEGER;
BEGIN
   SELECT COUNT(*) INTO l_installed
     FROM all_users WHERE username = 'CTXSYS';

   IF l_installed = 0 THEN
      DBMS_OUTPUT.PUT_LINE('Oracle Text: SKIPPED - CTXSYS not installed in this database.');
      RETURN;
   END IF;

   EXECUTE IMMEDIATE
      'CREATE INDEX ix_docs_smoke_body ON docs_smoke (body) ' ||
      'INDEXTYPE IS CTXSYS.CONTEXT';

   EXECUTE IMMEDIATE
      'SELECT COUNT(*) FROM docs_smoke WHERE CONTAINS(body, :1) > 0'
      INTO l_hits USING 'partition';

   IF l_hits <> 1 THEN
      RAISE_APPLICATION_ERROR(-20012, 'CONTAINS matched ' || l_hits || ' row(s), expected 1');
   END IF;
   DBMS_OUTPUT.PUT_LINE('Oracle Text: OK (CONTEXT index, CONTAINS with a bind)');
END;
/

-- ---------------------------------------------------------------------------
-- Oracle Spatial: skip loudly if MDSYS is not installed.
-- ---------------------------------------------------------------------------
DECLARE
   l_installed PLS_INTEGER;
   l_dist      NUMBER;
BEGIN
   SELECT COUNT(*) INTO l_installed
     FROM all_users WHERE username = 'MDSYS';

   IF l_installed = 0 THEN
      DBMS_OUTPUT.PUT_LINE('Oracle Spatial: SKIPPED - MDSYS not installed in this database.');
      RETURN;
   END IF;

   -- SDO_GEOM.SDO_DISTANCE between two points, 1 metre tolerance.
   EXECUTE IMMEDIATE q'[
      SELECT SDO_GEOM.SDO_DISTANCE(
                SDO_GEOMETRY(2001, 4326, SDO_POINT_TYPE(0, 0, NULL), NULL, NULL),
                SDO_GEOMETRY(2001, 4326, SDO_POINT_TYPE(0, 1, NULL), NULL, NULL),
                1) FROM dual]'
      INTO l_dist;

   IF l_dist IS NULL OR l_dist <= 0 THEN
      RAISE_APPLICATION_ERROR(-20013, 'SDO_DISTANCE returned ' || NVL(TO_CHAR(l_dist), 'NULL'));
   END IF;
   DBMS_OUTPUT.PUT_LINE('Oracle Spatial: OK (SDO_GEOMETRY, SDO_GEOM.SDO_DISTANCE)');
END;
/

PROMPT Specialized feature validation complete.
EXIT SUCCESS
