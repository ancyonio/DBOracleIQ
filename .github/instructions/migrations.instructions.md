---
applyTo: "sql/migrations/**,db/migration/**,**/V*__*.sql,**/*.migration.sql"
---

# Migration / Change-Script Standards

Layered on top of [plsql.instructions.md](plsql.instructions.md) for schema
change scripts. Authoritative guidance: [AGENTS.md](../../AGENTS.md).

- Make DDL **idempotent / re-runnable** where practical: guard `CREATE` with
  existence checks or use `CREATE OR REPLACE`; tolerate "already exists" on reruns.
- Ship a matching **rollback script** for every forward migration.
- Prefer **online** operations on large objects (`ALTER ... ONLINE`,
  `CREATE INDEX ... ONLINE`) to avoid blocking; add constraints
  `ENABLE NOVALIDATE`, then validate separately when the table is large.
- **Never** leave the schema half-changed: keep each script one logical,
  recoverable unit; avoid `COMMIT` placement that can strand a partial change.
- Gather statistics after large data or structural changes (`DBMS_STATS`).
- Name scripts with an ordered, sortable prefix (e.g. `V001__`, `V002__`) plus a
  descriptive slug; record intent and rollback pointer in a header comment.

## Before writing the script

Production DDL and data migration are **HIGH risk**
([AGENTS.md → Change Risk & Approval](../../AGENTS.md#change-risk--approval)):
named DBA approval, a change window and a rollback plan are mandatory, and the
AI never executes them. Two checks belong in the pull request:

```bash
# What else in the repository depends on the object you are changing?
python -m oracle_diag graph --repo . --object <OBJECT>

# Does the script use anything newer than the target release?
python -m oracle_diag lint --repo . --target 19c
```

Blast radius from the repository graph is a floor, not a ceiling — it cannot see
objects that exist only in the database or dependencies formed through dynamic
SQL. Confirm against `DBA_DEPENDENCIES` before executing.

## Statistics and plan stability

After a structural change, stale statistics produce worse plans than the change
itself. Gather statistics, then verify the plans that matter did not regress:

```bash
python -m oracle_diag compare before.html after.html --repo .
```

A `PLAN_HASH_VALUE` change for an unchanged statement is a regression signal,
not a coincidence. Capture baselines before a risky migration
(`sql/diagnostics/spm_baselines.sql`) so there is a known-good plan to return to.
