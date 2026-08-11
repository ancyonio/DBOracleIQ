CREATE OR REPLACE PACKAGE ut_pkg_billing AS
   --%suite(PKG_BILLING - charge application)
   --%suitepath(oracleoptiq.billing)
   --%rollback(manual)

   -- These tests manage their own transactions because the code under test
   -- commits. utPLSQL's automatic rollback cannot undo a committed change, so
   -- each test rebuilds its own fixture instead.

   --%beforeeach
   PROCEDURE reset_fixture;

   --%afterall
   PROCEDURE clean_fixture;

   ----------------------------------------------------------------------------
   -- Characterisation: what the LEGACY implementation does today.
   -- These must be written and green BEFORE the rewrite is trusted.
   ----------------------------------------------------------------------------
   --%test(Legacy applies the run rate to every pending charge)
   PROCEDURE legacy_applies_rate;

   --%test(Legacy leaves charges belonging to other runs untouched)
   PROCEDURE legacy_ignores_other_runs;

   --%test(Legacy leaves already-applied charges untouched)
   PROCEDURE legacy_ignores_applied;

   --%test(Legacy raises ORA-20101 when the run has no rate)
   --%throws(-20101)
   PROCEDURE legacy_raises_without_rate;

   ----------------------------------------------------------------------------
   -- Equivalence: the rewrite must be indistinguishable from the legacy code.
   -- This is the regression validation AGENTS.md requires before a
   -- transaction-boundary change may be proposed.
   ----------------------------------------------------------------------------
   --%test(Bulk rewrite produces byte-identical results to the legacy version)
   PROCEDURE bulk_matches_legacy;

   --%test(Bulk rewrite matches legacy across batch boundaries)
   PROCEDURE bulk_matches_legacy_across_batches;

   --%test(Bulk rewrite raises ORA-20101 when the run has no rate)
   --%throws(-20101)
   PROCEDURE bulk_raises_without_rate;

   ----------------------------------------------------------------------------
   -- Boundary and negative
   ----------------------------------------------------------------------------
   --%test(Empty run is a no-op rather than an error)
   PROCEDURE bulk_handles_empty_run;

   --%test(A single charge is handled correctly by the batched implementation)
   PROCEDURE bulk_handles_single_row;

   --%test(A batch size larger than the row count is handled)
   PROCEDURE bulk_handles_limit_above_rowcount;

   --%test(A zero rate is applied literally, not treated as missing)
   PROCEDURE bulk_handles_zero_rate;

   --%test(Negative amounts - credits - are preserved in sign)
   PROCEDURE bulk_preserves_credit_sign;

   ----------------------------------------------------------------------------
   -- Summary
   ----------------------------------------------------------------------------
   --%test(summarise_run totals applied charges)
   PROCEDURE summarise_totals;

   --%test(summarise_run is idempotent)
   PROCEDURE summarise_is_idempotent;

END ut_pkg_billing;
/
