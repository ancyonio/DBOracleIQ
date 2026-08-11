CREATE OR REPLACE PACKAGE pkg_billing AUTHID DEFINER AS
   /**
    * Billing charge application.
    *
    * Two implementations of the same business rule are published deliberately:
    *
    *   apply_charges_legacy  - the row-by-row + COMMIT-per-row original. This is
    *                           the code the AWR fixture correlates to
    *                           (log file sync = 41.2% of DB Time).
    *   apply_charges         - the FORALL rewrite with a single commit.
    *
    * They must be semantically identical. `ut_pkg_billing` proves it, and that
    * proof is the precondition for replacing one with the other in production.
    * See AGENTS.md -> Change Risk & Approval: transaction-boundary changes are
    * HIGH risk and require DBA approval even when the tests pass.
    */

   -- Raised when the run has no rate configured.
   e_no_rate EXCEPTION;
   PRAGMA EXCEPTION_INIT(e_no_rate, -20101);
   c_no_rate CONSTANT PLS_INTEGER := -20101;

   -- Default batch size for the bulk implementation. Sized to bound PGA:
   -- 500 rows x ~40 bytes per collection element is trivial per session, while
   -- still cutting context switches by three orders of magnitude.
   c_default_limit CONSTANT PLS_INTEGER := 500;

   /** Row-by-row implementation. Retained for regression comparison only. */
   PROCEDURE apply_charges_legacy (p_run_id IN NUMBER);

   /** Set-based/bulk implementation. Behaviour must match the legacy version. */
   PROCEDURE apply_charges (
      p_run_id IN NUMBER,
      p_limit  IN PLS_INTEGER DEFAULT c_default_limit
   );

   /** Rebuilds the summary row for a run. Idempotent. */
   PROCEDURE summarise_run (p_run_id IN NUMBER);

   /** Count of charges in a given status — used by tests and callers. */
   FUNCTION charge_count (
      p_run_id IN NUMBER,
      p_status IN VARCHAR2 DEFAULT NULL
   ) RETURN PLS_INTEGER;

END pkg_billing;
/
