---
applyTo: "**/*.sql,**/*.pks,**/*.pkb,**/*.prc,**/*.fnc,**/*.trg,**/*.pkg,**/*.typ,**/*.vw"
---

# PL/SQL File Standards

These rules apply automatically when editing Oracle SQL / PL/SQL files. The
authoritative standards are in [AGENTS.md](../../AGENTS.md); this file carries
the rules that matter *while you are typing*, so they are in context without
loading 3,000 lines. More specific rules layer on top for tests, packages and
migrations (the other `*.instructions.md` files here).

## Security & correctness

- **Bind values; validate identifiers.** Never concatenate a variable into SQL
  text. Values go through `USING`; identifiers cannot be bound, so validate them
  with `DBMS_ASSERT.SIMPLE_SQL_NAME` / `SQL_OBJECT_NAME` / `ENQUOTE_NAME`
  against an allow-list. `python -m oracle_diag scan --repo .` fails CI on the
  concatenation pattern.
- **Declare `AUTHID` explicitly** on any unit that builds dynamic SQL. Omitting
  it defaults to `DEFINER`, which runs caller-supplied text with the owner's
  privileges — the standard escalation shape.
- **No `WHEN OTHERS THEN NULL`.** Every handler logs `SQLCODE`, `SQLERRM` and
  `DBMS_UTILITY.FORMAT_ERROR_BACKTRACE`, then re-raises unless it genuinely
  handles the error. Catch specific exceptions by name with
  `PRAGMA EXCEPTION_INIT` where you mean "this one is expected".
- **Least privilege**: grant to roles, never `ANY` privileges, never to `PUBLIC`.
- **No credentials in source.** Use a wallet or `DBMS_CREDENTIAL`.

## Performance

- **Set-based first.** The order of preference is
  `pure SQL` → `BULK COLLECT + FORALL` → row-by-row. Move up this list, never
  down.
- **`BULK COLLECT` always has a `LIMIT`**, sized against available PGA, and the
  chosen size is justified in a comment. `FORALL` that must tolerate partial
  failure uses `SAVE EXCEPTIONS` with `SQL%BULK_EXCEPTIONS` handling.
- **Never `COMMIT` inside a row loop.** It shows up as `log file sync` in AWR
  and it is the single most common cause of a slow batch. Commit per batch, and
  state the restart/recovery consequence when you change a transaction boundary.
- **Keep predicates sargable** — no functions on indexed columns in `WHERE`
  unless a matching function-based index exists.
- **Hot loops** use `PLS_INTEGER`/`SIMPLE_INTEGER`; large `IN OUT` collections
  are passed `NOCOPY` (noting its exception semantics).
- **No performance claim without evidence.** Base plan reasoning on the runtime
  plan (`DBMS_XPLAN.DISPLAY_CURSOR(..., 'ALLSTATS LAST')`), never `EXPLAIN PLAN`
  alone. Where no measurement exists, write `Requires runtime validation.`
- **Never assume `Full Table Scan = bad`.** For a large row percentage it is the
  correct plan.

## Transactions & concurrency

- Transaction boundaries belong to the caller wherever possible; a procedure
  that commits cannot be composed into a larger unit of work.
- Autonomous transactions are for logging, not business logic.
- Index every foreign key whose parent takes DML — an unindexed FK causes
  `enq: TM - contention` on the whole table.
- A monotonically increasing leading index column (sequence, `SYSDATE`)
  concentrates inserts on one leaf block: expect
  `enq: TX - index contention`.

## Version compatibility

- State the **minimum Oracle version** for any feature you use. The repository
  target is **19c** unless the file says otherwise; `python -m oracle_diag lint
  --repo . --target 19c` fails CI on anything newer.
- Deprecated and not to be introduced: `LONG` / `LONG RAW` (use CLOB/BLOB), the
  `RULE` hint, `(+)` outer joins (use ANSI syntax), `DBMS_JOB` (use
  `DBMS_SCHEDULER`), `UTL_FILE` with literal paths (use a directory object).

## Naming conventions

- Parameters `p_`, locals `v_`/`l_`, constants `c_`, cursors `cur_`/`c_`,
  types `t_`, exceptions `e_`.
- Objects: procedures `<ENTITY>_<ACTION>_<SUFFIX>`, tables `<ENTITY>_<TYPE>`;
  constraints `pk_`/`fk_`/`chk_`/`uk_`; indexes `idx_`/`ix_`.

## Documentation

- Every procedure, function and package carries the standard header block
  (Purpose, Parameters, Dependencies, Exceptions, Modification History) from
  `AGENTS.md` → Stored Procedures Development.
- Comment *why*, not *what*. A comment explaining a deliberate anti-pattern
  (as in `sql/app/03_pkg_billing.pkb`) is worth more than ten restating syntax.

## Before you propose a change

Changes to transactions, triggers, privileges, partitioning, materialized
views, dynamic SQL or production DDL are **HIGH risk**: they need a named DBA
approver, a change window and a rollback plan
([AGENTS.md → Change Risk & Approval](../../AGENTS.md#change-risk--approval)).
Check the blast radius first:

```bash
python -m oracle_diag graph --repo . --object <TABLE_OR_PACKAGE>
```
