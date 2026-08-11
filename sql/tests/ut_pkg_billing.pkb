CREATE OR REPLACE PACKAGE BODY ut_pkg_billing AS

   c_run     CONSTANT NUMBER := 9001;
   c_other   CONSTANT NUMBER := 9002;
   c_norate  CONSTANT NUMBER := 9003;

   ---------------------------------------------------------------------------
   -- Fixture helpers
   ---------------------------------------------------------------------------
   PROCEDURE seed_charges (
      p_run_id IN NUMBER,
      p_count  IN PLS_INTEGER,
      p_amount IN NUMBER      DEFAULT 100,
      p_status IN VARCHAR2    DEFAULT 'PENDING',
      p_offset IN PLS_INTEGER DEFAULT 0
   ) IS
   BEGIN
      FORALL i IN 1 .. p_count
         INSERT INTO billing_charges (charge_id, run_id, account_id, amount, status)
         VALUES (p_run_id * 1000 + p_offset + i, p_run_id, 500 + i, p_amount, p_status);
   END seed_charges;

   PROCEDURE reset_fixture IS
   BEGIN
      DELETE FROM billing_run_summary WHERE run_id IN (c_run, c_other, c_norate);
      DELETE FROM billing_charges     WHERE run_id IN (c_run, c_other, c_norate);
      DELETE FROM billing_rates       WHERE run_id IN (c_run, c_other, c_norate);

      INSERT INTO billing_rates (run_id, rate) VALUES (c_run,   1.5);
      INSERT INTO billing_rates (run_id, rate) VALUES (c_other, 2.0);
      -- c_norate deliberately has no rate row.
      COMMIT;
   END reset_fixture;

   PROCEDURE clean_fixture IS
   BEGIN
      DELETE FROM billing_run_summary WHERE run_id IN (c_run, c_other, c_norate);
      DELETE FROM billing_charges     WHERE run_id IN (c_run, c_other, c_norate);
      DELETE FROM billing_rates       WHERE run_id IN (c_run, c_other, c_norate);
      COMMIT;
   END clean_fixture;

   /** Snapshot of a run's charges, ordered, for equivalence comparison. */
   FUNCTION charge_snapshot (p_run_id IN NUMBER) RETURN ut_varchar2_list IS
      l_rows ut_varchar2_list;
   BEGIN
      SELECT charge_id || '|' || TO_CHAR(amount, 'FM99999999990.00') || '|' || status
        BULK COLLECT INTO l_rows
        FROM billing_charges
       WHERE run_id = p_run_id
       ORDER BY charge_id;
      RETURN l_rows;
   END charge_snapshot;

   ---------------------------------------------------------------------------
   -- Characterisation of the legacy implementation
   ---------------------------------------------------------------------------
   PROCEDURE legacy_applies_rate IS
      l_applied PLS_INTEGER;
      l_total   NUMBER;
   BEGIN
      seed_charges(c_run, 5, p_amount => 100);
      COMMIT;

      pkg_billing.apply_charges_legacy(c_run);

      SELECT COUNT(*), SUM(amount) INTO l_applied, l_total
        FROM billing_charges WHERE run_id = c_run AND status = 'APPLIED';

      ut.expect(l_applied, 'all five charges applied').to_equal(5);
      ut.expect(l_total, 'each 100 becomes 150 at rate 1.5').to_equal(750);
   END legacy_applies_rate;

   PROCEDURE legacy_ignores_other_runs IS
      l_other_amount NUMBER;
   BEGIN
      seed_charges(c_run,   3, p_amount => 100);
      seed_charges(c_other, 3, p_amount => 100, p_offset => 100);
      COMMIT;

      pkg_billing.apply_charges_legacy(c_run);

      SELECT SUM(amount) INTO l_other_amount
        FROM billing_charges WHERE run_id = c_other;

      ut.expect(l_other_amount, 'other run untouched').to_equal(300);
      ut.expect(pkg_billing.charge_count(c_other, 'PENDING')).to_equal(3);
   END legacy_ignores_other_runs;

   PROCEDURE legacy_ignores_applied IS
      l_amount NUMBER;
   BEGIN
      seed_charges(c_run, 2, p_amount => 100, p_status => 'APPLIED');
      COMMIT;

      pkg_billing.apply_charges_legacy(c_run);

      SELECT SUM(amount) INTO l_amount FROM billing_charges WHERE run_id = c_run;
      ut.expect(l_amount, 'already-applied rows are not re-rated').to_equal(200);
   END legacy_ignores_applied;

   PROCEDURE legacy_raises_without_rate IS
   BEGIN
      seed_charges(c_norate, 2);
      COMMIT;
      pkg_billing.apply_charges_legacy(c_norate);
   END legacy_raises_without_rate;

   ---------------------------------------------------------------------------
   -- Equivalence: legacy vs bulk
   ---------------------------------------------------------------------------
   PROCEDURE bulk_matches_legacy IS
      l_legacy ut_varchar2_list;
      l_bulk   ut_varchar2_list;
   BEGIN
      -- Run the legacy implementation over run A and capture the result.
      seed_charges(c_run, 7, p_amount => 123.45);
      COMMIT;
      pkg_billing.apply_charges_legacy(c_run);
      l_legacy := charge_snapshot(c_run);

      -- Rebuild identical data and run the rewrite over it.
      reset_fixture;
      seed_charges(c_run, 7, p_amount => 123.45);
      COMMIT;
      pkg_billing.apply_charges(c_run);
      l_bulk := charge_snapshot(c_run);

      ut.expect(ANYDATA.convertCollection(l_bulk),
                'bulk rewrite is indistinguishable from the legacy implementation')
        .to_equal(ANYDATA.convertCollection(l_legacy));
   END bulk_matches_legacy;

   PROCEDURE bulk_matches_legacy_across_batches IS
      l_legacy ut_varchar2_list;
      l_bulk   ut_varchar2_list;
   BEGIN
      -- 25 rows with a LIMIT of 10 exercises three fetches, the last partial:
      -- the boundary where naive bulk loops drop or duplicate rows.
      seed_charges(c_run, 25, p_amount => 10);
      COMMIT;
      pkg_billing.apply_charges_legacy(c_run);
      l_legacy := charge_snapshot(c_run);

      reset_fixture;
      seed_charges(c_run, 25, p_amount => 10);
      COMMIT;
      pkg_billing.apply_charges(c_run, p_limit => 10);
      l_bulk := charge_snapshot(c_run);

      ut.expect(l_bulk.COUNT, 'no rows lost at a batch boundary').to_equal(25);
      ut.expect(ANYDATA.convertCollection(l_bulk))
        .to_equal(ANYDATA.convertCollection(l_legacy));
   END bulk_matches_legacy_across_batches;

   PROCEDURE bulk_raises_without_rate IS
   BEGIN
      seed_charges(c_norate, 2);
      COMMIT;
      pkg_billing.apply_charges(c_norate);
   END bulk_raises_without_rate;

   ---------------------------------------------------------------------------
   -- Boundary and negative
   ---------------------------------------------------------------------------
   PROCEDURE bulk_handles_empty_run IS
   BEGIN
      pkg_billing.apply_charges(c_run);   -- no charges seeded
      ut.expect(pkg_billing.charge_count(c_run), 'empty run is a no-op').to_equal(0);
   END bulk_handles_empty_run;

   PROCEDURE bulk_handles_single_row IS
      l_amount NUMBER;
   BEGIN
      seed_charges(c_run, 1, p_amount => 80);
      COMMIT;

      pkg_billing.apply_charges(c_run, p_limit => 500);

      SELECT amount INTO l_amount FROM billing_charges WHERE run_id = c_run;
      ut.expect(l_amount).to_equal(120);
   END bulk_handles_single_row;

   PROCEDURE bulk_handles_limit_above_rowcount IS
   BEGIN
      seed_charges(c_run, 3, p_amount => 100);
      COMMIT;

      pkg_billing.apply_charges(c_run, p_limit => 5000);

      ut.expect(pkg_billing.charge_count(c_run, 'APPLIED')).to_equal(3);
      ut.expect(pkg_billing.charge_count(c_run, 'PENDING')).to_equal(0);
   END bulk_handles_limit_above_rowcount;

   PROCEDURE bulk_handles_zero_rate IS
      l_total NUMBER;
   BEGIN
      UPDATE billing_rates SET rate = 0 WHERE run_id = c_run;
      seed_charges(c_run, 4, p_amount => 100);
      COMMIT;

      pkg_billing.apply_charges(c_run);

      SELECT SUM(amount) INTO l_total FROM billing_charges WHERE run_id = c_run;
      ut.expect(l_total, 'a zero rate zeroes the amounts - it is not "no rate"')
        .to_equal(0);
      ut.expect(pkg_billing.charge_count(c_run, 'APPLIED')).to_equal(4);
   END bulk_handles_zero_rate;

   PROCEDURE bulk_preserves_credit_sign IS
      l_total NUMBER;
   BEGIN
      seed_charges(c_run, 2, p_amount => -50);
      COMMIT;

      pkg_billing.apply_charges(c_run);

      SELECT SUM(amount) INTO l_total FROM billing_charges WHERE run_id = c_run;
      ut.expect(l_total, 'credits stay credits at rate 1.5').to_equal(-150);
   END bulk_preserves_credit_sign;

   ---------------------------------------------------------------------------
   -- Summary
   ---------------------------------------------------------------------------
   PROCEDURE summarise_totals IS
      l_total NUMBER;
      l_count NUMBER;
   BEGIN
      seed_charges(c_run, 4, p_amount => 25);
      COMMIT;
      pkg_billing.apply_charges(c_run);

      pkg_billing.summarise_run(c_run);

      SELECT total_amount, charge_count INTO l_total, l_count
        FROM billing_run_summary WHERE run_id = c_run;

      ut.expect(l_total, '4 x 25 x 1.5').to_equal(150);
      ut.expect(l_count).to_equal(4);
   END summarise_totals;

   PROCEDURE summarise_is_idempotent IS
      l_rows NUMBER;
   BEGIN
      seed_charges(c_run, 3, p_amount => 10);
      COMMIT;
      pkg_billing.apply_charges(c_run);

      pkg_billing.summarise_run(c_run);
      pkg_billing.summarise_run(c_run);
      pkg_billing.summarise_run(c_run);

      SELECT COUNT(*) INTO l_rows FROM billing_run_summary WHERE run_id = c_run;
      ut.expect(l_rows, 'MERGE must not duplicate the summary row').to_equal(1);
   END summarise_is_idempotent;

END ut_pkg_billing;
/
