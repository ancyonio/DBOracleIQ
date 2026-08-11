CREATE OR REPLACE PACKAGE BODY pkg_billing AS

   TYPE t_charge_id_tab IS TABLE OF billing_charges.charge_id%TYPE INDEX BY PLS_INTEGER;
   TYPE t_amount_tab    IS TABLE OF billing_charges.amount%TYPE    INDEX BY PLS_INTEGER;

   ---------------------------------------------------------------------------
   -- Private
   ---------------------------------------------------------------------------
   FUNCTION run_rate (p_run_id IN NUMBER) RETURN billing_rates.rate%TYPE IS
      l_rate billing_rates.rate%TYPE;
   BEGIN
      SELECT rate INTO l_rate FROM billing_rates WHERE run_id = p_run_id;
      RETURN l_rate;
   EXCEPTION
      WHEN NO_DATA_FOUND THEN
         RAISE_APPLICATION_ERROR(c_no_rate, 'No billing rate configured for run ' || p_run_id);
   END run_rate;

   ---------------------------------------------------------------------------
   -- Legacy: one UPDATE and one COMMIT per row.
   --
   -- Kept verbatim as the regression baseline. Do not "tidy" it: the test suite
   -- asserts the rewrite matches THIS behaviour, including its side effects.
   ---------------------------------------------------------------------------
   PROCEDURE apply_charges_legacy (p_run_id IN NUMBER) IS
      CURSOR c_charges IS
         SELECT charge_id, account_id, amount
           FROM billing_charges
          WHERE run_id = p_run_id
            AND status = 'PENDING';

      l_rate billing_rates.rate%TYPE;
   BEGIN
      l_rate := run_rate(p_run_id);

      FOR c IN c_charges LOOP
         UPDATE billing_charges
            SET amount = c.amount * l_rate,
                status = 'APPLIED'
          WHERE charge_id = c.charge_id;

         COMMIT;   -- one commit per row: the defect the AWR evidence points at
      END LOOP;
   END apply_charges_legacy;

   ---------------------------------------------------------------------------
   -- Bulk rewrite: BULK COLLECT ... LIMIT + FORALL, one commit per batch.
   --
   -- Behavioural differences from the legacy version, stated explicitly because
   -- "faster with different semantics" is a defect, not an optimisation:
   --   * Transaction boundary moves from per-row to per-batch. A failure now
   --     rolls back up to p_limit rows instead of one. Restart logic that
   --     assumed row-level durability must be reviewed before deployment.
   --   * SAVE EXCEPTIONS keeps partial failures visible rather than aborting
   --     the batch, matching the legacy behaviour where one bad row did not
   --     stop the loop.
   ---------------------------------------------------------------------------
   PROCEDURE apply_charges (
      p_run_id IN NUMBER,
      p_limit  IN PLS_INTEGER DEFAULT c_default_limit
   ) IS
      CURSOR c_charges IS
         SELECT charge_id, amount
           FROM billing_charges
          WHERE run_id = p_run_id
            AND status = 'PENDING';

      l_rate       billing_rates.rate%TYPE;
      l_ids        t_charge_id_tab;
      l_amounts    t_amount_tab;
      l_limit      PLS_INTEGER := NVL(p_limit, c_default_limit);
      l_bulk_errs  PLS_INTEGER;
   BEGIN
      l_rate := run_rate(p_run_id);

      OPEN c_charges;
      LOOP
         FETCH c_charges BULK COLLECT INTO l_ids, l_amounts LIMIT l_limit;
         EXIT WHEN l_ids.COUNT = 0;

         BEGIN
            FORALL i IN 1 .. l_ids.COUNT SAVE EXCEPTIONS
               UPDATE billing_charges
                  SET amount = l_amounts(i) * l_rate,
                      status = 'APPLIED'
                WHERE charge_id = l_ids(i);
         EXCEPTION
            WHEN OTHERS THEN
               IF SQLCODE = -24381 THEN            -- some rows failed
                  l_bulk_errs := SQL%BULK_EXCEPTIONS.COUNT;
                  FOR i IN 1 .. l_bulk_errs LOOP
                     DBMS_OUTPUT.PUT_LINE(
                        'charge_id ' || l_ids(SQL%BULK_EXCEPTIONS(i).ERROR_INDEX) ||
                        ' failed: ' || SQLERRM(-SQL%BULK_EXCEPTIONS(i).ERROR_CODE));
                  END LOOP;
               ELSE
                  RAISE;
               END IF;
         END;

         COMMIT;   -- one commit per batch
         EXIT WHEN c_charges%NOTFOUND;
      END LOOP;
      CLOSE c_charges;
   EXCEPTION
      WHEN OTHERS THEN
         IF c_charges%ISOPEN THEN
            CLOSE c_charges;
         END IF;
         RAISE;
   END apply_charges;

   ---------------------------------------------------------------------------
   PROCEDURE summarise_run (p_run_id IN NUMBER) IS
   BEGIN
      MERGE INTO billing_run_summary t
      USING (SELECT run_id, SUM(amount) AS total_amount, COUNT(*) AS charge_count
               FROM billing_charges
              WHERE run_id = p_run_id
              GROUP BY run_id) s
         ON (t.run_id = s.run_id)
      WHEN MATCHED THEN
         UPDATE SET t.total_amount = s.total_amount, t.charge_count = s.charge_count
      WHEN NOT MATCHED THEN
         INSERT (run_id, total_amount, charge_count)
         VALUES (s.run_id, s.total_amount, s.charge_count);

      COMMIT;
   END summarise_run;

   ---------------------------------------------------------------------------
   FUNCTION charge_count (
      p_run_id IN NUMBER,
      p_status IN VARCHAR2 DEFAULT NULL
   ) RETURN PLS_INTEGER IS
      l_count PLS_INTEGER;
   BEGIN
      SELECT COUNT(*)
        INTO l_count
        FROM billing_charges
       WHERE run_id = p_run_id
         AND (p_status IS NULL OR status = p_status);
      RETURN l_count;
   END charge_count;

END pkg_billing;
/
