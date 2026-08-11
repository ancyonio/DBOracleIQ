-- ============================================================================
-- Billing demo schema — the object under test for the utPLSQL corpus.
--
-- This is the code the AWR fixture correlates to: SQL_ID 3m6xnnx7z3wz5 maps to
-- PKG_BILLING.APPLY_CHARGES_LEGACY. The package deliberately ships BOTH the
-- defective row-by-row implementation and the FORALL rewrite, so the test suite
-- can prove they are semantically identical before anyone deploys the rewrite.
--
-- Idempotent: safe to re-run.
-- ============================================================================

SET DEFINE OFF
WHENEVER SQLERROR EXIT FAILURE

-- ---------------------------------------------------------------------------
-- Tables
-- ---------------------------------------------------------------------------
DECLARE
   e_not_exists EXCEPTION;
   PRAGMA EXCEPTION_INIT(e_not_exists, -942);
   PROCEDURE drop_if_present (p_name IN VARCHAR2) IS
   BEGIN
      EXECUTE IMMEDIATE 'DROP TABLE ' || DBMS_ASSERT.SIMPLE_SQL_NAME(p_name) || ' PURGE';
   EXCEPTION
      WHEN e_not_exists THEN NULL;   -- first run
   END drop_if_present;
BEGIN
   drop_if_present('billing_run_summary');
   drop_if_present('billing_charges');
   drop_if_present('billing_rates');
END;
/

CREATE TABLE billing_rates (
   run_id      NUMBER(10)    NOT NULL,
   rate        NUMBER(10,4)  NOT NULL,
   CONSTRAINT pk_billing_rates PRIMARY KEY (run_id)
);

CREATE TABLE billing_charges (
   charge_id   NUMBER(12)    NOT NULL,
   run_id      NUMBER(10)    NOT NULL,
   account_id  NUMBER(12)    NOT NULL,
   amount      NUMBER(14,2)  NOT NULL,
   status      VARCHAR2(10)  NOT NULL,
   CONSTRAINT pk_billing_charges PRIMARY KEY (charge_id),
   CONSTRAINT fk_billing_charges_run FOREIGN KEY (run_id)
      REFERENCES billing_rates (run_id),
   CONSTRAINT ck_billing_charges_status
      CHECK (status IN ('PENDING', 'APPLIED', 'REJECTED'))
);

-- Index the foreign key: an unindexed FK causes enq: TM - contention on
-- parent DML, which is exactly the finding the wait-event knowledge base maps.
CREATE INDEX ix_billing_charges_run ON billing_charges (run_id, status);

CREATE TABLE billing_run_summary (
   run_id        NUMBER(10)   NOT NULL,
   total_amount  NUMBER(16,2),
   charge_count  NUMBER(10),
   CONSTRAINT pk_billing_run_summary PRIMARY KEY (run_id)
);

COMMENT ON TABLE  billing_charges IS 'Charges awaiting rate application for a billing run';
COMMENT ON COLUMN billing_charges.status IS 'PENDING -> APPLIED once the run rate is applied';

EXIT SUCCESS
