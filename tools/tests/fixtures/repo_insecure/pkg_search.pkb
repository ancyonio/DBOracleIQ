CREATE OR REPLACE PACKAGE BODY pkg_search AS

   -- UNSAFE: the predicate is concatenated straight from a caller parameter.
   -- This is the injection shape the scanner must catch.
   FUNCTION find_orders (p_filter IN VARCHAR2) RETURN SYS_REFCURSOR IS
      l_cur SYS_REFCURSOR;
      l_sql VARCHAR2(4000);
   BEGIN
      l_sql := 'SELECT order_id FROM orders WHERE ' || p_filter;
      OPEN l_cur FOR l_sql;
      RETURN l_cur;
   END find_orders;

   -- UNSAFE: dynamic table name with no validation.
   PROCEDURE purge (p_table IN VARCHAR2) IS
   BEGIN
      EXECUTE IMMEDIATE 'DELETE FROM ' || p_table;
   END purge;

   -- SAFE: identifier validated with DBMS_ASSERT, value bound with USING.
   PROCEDURE archive (p_table IN VARCHAR2, p_before IN DATE) IS
      l_sql VARCHAR2(4000);
   BEGIN
      l_sql := 'DELETE FROM ' || DBMS_ASSERT.SIMPLE_SQL_NAME(p_table)
               || ' WHERE created_on < :1';
      EXECUTE IMMEDIATE l_sql USING p_before;
   END archive;

   -- HIGH: the handler discards every error.
   PROCEDURE refresh_cache IS
   BEGIN
      EXECUTE IMMEDIATE 'BEGIN dbms_mview.refresh(''MV_ORDERS''); END;';
   EXCEPTION
      WHEN OTHERS THEN
         NULL;
   END refresh_cache;

END pkg_search;
/

GRANT SELECT ANY TABLE TO app_reader;
GRANT EXECUTE ON pkg_search TO PUBLIC;
