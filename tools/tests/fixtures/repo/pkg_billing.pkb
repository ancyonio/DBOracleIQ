CREATE OR REPLACE PACKAGE BODY pkg_billing AS

   -- Applies pending charges for a billing run.
   -- Deliberately written with the classic row-by-row + COMMIT anti-pattern so
   -- the diagnostics toolchain has something real to correlate an AWR
   -- "log file sync" finding against.
   PROCEDURE apply_charges (p_run_id IN NUMBER) IS
      CURSOR c_charges IS
         SELECT charge_id, account_id, amount
           FROM billing_charges
          WHERE run_id = p_run_id
            AND status = 'PENDING';

      v_rate NUMBER;
   BEGIN
      SELECT rate INTO v_rate FROM billing_rates WHERE run_id = p_run_id;

      FOR c IN c_charges LOOP
         UPDATE billing_charges SET amount = c.amount * v_rate, status = 'APPLIED' WHERE charge_id = c.charge_id;

         COMMIT;   -- one commit per row: the defect the AWR evidence points at
      END LOOP;
   END apply_charges;

   PROCEDURE summarise_run (p_run_id IN NUMBER) IS
   BEGIN
      INSERT INTO billing_run_summary (run_id, total_amount, charge_count)
      SELECT run_id, SUM(amount), COUNT(*) FROM billing_charges WHERE run_id = p_run_id GROUP BY run_id;

      COMMIT;
   END summarise_run;

END pkg_billing;
/
