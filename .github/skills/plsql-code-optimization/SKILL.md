---
name: plsql-code-optimization
description: >-
  Optimize the compiled and runtime behavior of Oracle PL/SQL program units —
  distinct from SQL statement tuning. USE FOR: setting PLSQL_OPTIMIZE_LEVEL and
  automatic subprogram inlining (PRAGMA INLINE); native compilation
  (PLSQL_CODE_TYPE = NATIVE); choosing fast datatypes (PLS_INTEGER,
  SIMPLE_INTEGER, SIMPLE_FLOAT/DOUBLE); reducing SQL↔PL/SQL context switches
  (PRAGMA UDF, WITH-clause functions); function RESULT_CACHE and DETERMINISTIC;
  NOCOPY parameter passing; conditional compilation to strip debug code; and
  profiling with DBMS_HPROF (hierarchical) and DBMS_PROFILER (line). Triggers:
  "optimize this pl/sql", "plsql is slow / high CPU", "make this function faster",
  "reduce context switches", "plsql_optimize_level", "native compilation",
  "pragma inline", "pls_integer vs number", "result cache", "profile pl/sql",
  "dbms_hprof", "nocopy". NOT FOR: SQL statement / index tuning (use
  plsql-query-tuning), bulk DML design (use plsql-bulk-processing), parallel /
  Resource Manager config (use plsql-parallelism-resources).
---

<!-- Generated from .claude/skills/plsql-code-optimization/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# PL/SQL Code & Runtime Optimization

Act as a PL/SQL Performance Engineer. Speed up how a program unit **compiles and
executes** — after SQL statements themselves are already tuned. Preserve behavior;
measure every change.

## When to use

- A function/procedure is CPU-bound or called at very high frequency.
- Tight numeric loops, per-row function calls from SQL, or heavy `IN OUT` copies.
- You need to profile PL/SQL to locate the real hotspot.

## Optimization levers

| Lever | Technique | Notes |
|-------|-----------|-------|
| **Compiler** | `PLSQL_OPTIMIZE_LEVEL = 2` (default) or `3` | Level 3 enables automatic inlining; force with `PRAGMA INLINE(name,'YES')`. |
| **Native compilation** | `ALTER {PROCEDURE\|FUNCTION\|PACKAGE} x COMPILE PLSQL_CODE_TYPE = NATIVE` | Big win for compute-heavy, control-flow-heavy code; little benefit for SQL-bound code. |
| **Datatypes** | `PLS_INTEGER`/`SIMPLE_INTEGER` for counters & integer math | `SIMPLE_INTEGER` skips null/overflow checks (fastest); use `SIMPLE_FLOAT`/`SIMPLE_DOUBLE` for reals. |
| **Context switches** | Bulk, `PRAGMA UDF`, WITH-clause functions, or pure-SQL rewrite | Each SQL↔PL/SQL crossing is costly at scale. |
| **Caching** | `RESULT_CACHE`, `DETERMINISTIC`, scalar-subquery caching | Only for stable, side-effect-free lookups. |
| **Parameters** | `NOCOPY` for large `IN OUT` collections/records/LOBs | Passes by reference; know the exception-rollback aliasing caveat. |
| **Instrumentation** | Conditional compilation `$IF $$debug $THEN ... $END` | Removes debug/logging overhead from production builds. |

## Key patterns

```sql
-- Force-inline a hot helper (needs PLSQL_OPTIMIZE_LEVEL >= 2)
PRAGMA INLINE(calc_bonus, 'YES');
l_bonus := calc_bonus(l_salary);

-- Callable-from-SQL function with reduced context-switch cost
FUNCTION fmt_name(p IN VARCHAR2) RETURN VARCHAR2 IS
    PRAGMA UDF;
BEGIN
    RETURN INITCAP(p);
END;

-- Recompile hot code natively
ALTER FUNCTION score_customer COMPILE PLSQL_CODE_TYPE = NATIVE REUSE SETTINGS;
```

## Profile first — measure, don't guess

- **`DBMS_HPROF`** (hierarchical): captures the call tree with self/descendant time —
  best for finding *which* subprogram dominates. Analyze with `plshprof` or the
  `DBMS_HPROF` analyze APIs.
- **`DBMS_PROFILER`**: per-line execution counts and time for line-level hotspots.
- Optimize the largest **self-time** consumer, re-profile, and confirm the delta.

## Output format

1. **Bottleneck analysis** — context switches, datatype cost, PVM overhead, copy cost.
2. **Optimized code + settings** — refactor plus `ALTER`/session directives.
3. **Profiling plan** — how to capture and interpret `DBMS_HPROF`/`DBMS_PROFILER`.
4. **Verification** — expected improvement and how to confirm it.

## Related assets

- Prompt: `.github/prompts/plsql-code-optimization.prompt.md`
- Standards: `AGENTS.md` → Performance Optimization Guidelines → PL/SQL Performance Optimization
- Companion skills: `plsql-query-tuning`, `plsql-bulk-processing`, `plsql-legacy-refactoring`
