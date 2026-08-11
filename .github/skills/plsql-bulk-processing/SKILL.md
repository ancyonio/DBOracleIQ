---
name: plsql-bulk-processing
description: >-
  Convert row-by-row ("slow-by-slow") PL/SQL into set-based and bulk operations
  for high-throughput data processing. USE FOR: choosing between SELECT INTO,
  implicit cursors, and bulk patterns; implementing BULK COLLECT with LIMIT;
  writing FORALL DML with SAVE EXCEPTIONS; handling SQL%BULK_EXCEPTIONS; batch
  archive/migration loops; SYS_REFCURSOR usage; and memory-safe collection sizing.
  Triggers: "bulk collect", "forall", "process millions of rows", "cursor loop is
  slow", "batch update", "migrate large table", "save exceptions", "avoid
  row-by-row". NOT FOR: single-statement SQL tuning (use plsql-query-tuning),
  parallel DML / Resource Manager (use plsql-parallelism-resources).
---

<!-- Generated from .claude/skills/plsql-bulk-processing/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Cursors & Bulk Processing

Act as a Backend Optimization Engineer. Eliminate row-by-row context switching by
choosing the smallest, most set-based construct that fits the volume.

## Strategy selection matrix

| Volume | Construct |
|--------|-----------|
| Single row | `SELECT ... INTO` (handle `NO_DATA_FOUND` / `TOO_MANY_ROWS`) |
| < ~100 rows, read-only | Implicit cursor `FOR rec IN (SELECT ...)` |
| Pure DML, source is a query | **Set-based** `INSERT INTO ... SELECT` or `MERGE` (fastest — no PL/SQL loop) |
| Large sets needing PL/SQL logic | **BULK COLLECT + FORALL** with `LIMIT` |
| Dynamic / caller-defined result | `SYS_REFCURSOR` |

> Prefer a single set-based SQL statement over any loop when no per-row procedural
> logic is required. Bulk processing is the fallback when procedural logic is needed.

## Canonical bulk pattern

```sql
DECLARE
    CURSOR c_src IS SELECT /*+ ... */ * FROM source_table WHERE ...;
    TYPE t_tab IS TABLE OF c_src%ROWTYPE;
    l_rows t_tab;
    l_limit CONSTANT PLS_INTEGER := 5000;   -- tune 1000–10000 by row width
    e_dml_errors EXCEPTION;
    PRAGMA EXCEPTION_INIT(e_dml_errors, -24381);
BEGIN
    OPEN c_src;
    LOOP
        FETCH c_src BULK COLLECT INTO l_rows LIMIT l_limit;
        EXIT WHEN l_rows.COUNT = 0;

        BEGIN
            FORALL i IN 1 .. l_rows.COUNT SAVE EXCEPTIONS
                UPDATE target_table t
                   SET t.col = l_rows(i).col
                 WHERE t.id = l_rows(i).id;
        EXCEPTION
            WHEN e_dml_errors THEN
                FOR j IN 1 .. SQL%BULK_EXCEPTIONS.COUNT LOOP
                    -- log SQL%BULK_EXCEPTIONS(j).ERROR_INDEX / .ERROR_CODE
                    NULL;
                END LOOP;
        END;
        COMMIT;   -- commit per batch, never per row
    END LOOP;
    CLOSE c_src;
END;
/
```

## Rules

- Always use `LIMIT` — unbounded `BULK COLLECT` can exhaust PGA.
- Use `SAVE EXCEPTIONS` so one bad row does not abort the whole batch; inspect
  `SQL%BULK_EXCEPTIONS(i).ERROR_INDEX` and `ERROR_CODE`.
- Commit once per fetched batch, never inside a per-row loop (prevents "snapshot too old").
- Pass large collections with `NOCOPY` to avoid copy overhead.
- Use `FORALL ... INDICES OF` / `VALUES OF` for sparse collections after filtering.
- Prefer `INSERT /*+ APPEND */ ... SELECT` for direct-path bulk loads when applicable.

## Output format

1. **Chosen strategy** and why (volume, logic, restartability).
2. **Code** with batching, exception capture, and commit boundaries.
3. **Tuning notes** — LIMIT sizing, memory, and restart considerations.

## Related assets

- Prompt: `.github/prompts/cursor-and-bulk-processing.prompt.md`
- Standards: `AGENTS.md` → Performance Optimization Guidelines
