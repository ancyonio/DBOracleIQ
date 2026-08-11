---
mode: agent
description: "Optimize PL/SQL: compiler optimize level, native compilation, subprogram inlining, fast datatypes, DBMS_HPROF profiling."
---

# Prompt: PL/SQL Code & Runtime Optimization

**Goal:** Make PL/SQL *program units* run faster by tuning compiler settings, data
types, and runtime patterns — distinct from SQL statement tuning.

**Instructions for Copilot:**
Act as a PL/SQL Performance Engineer. Optimize the compiled and executed behavior of
the code, then prove the gain with profiling. Never change business behavior.

**Optimization Checklist:**

1. **Compiler optimization:** Set `PLSQL_OPTIMIZE_LEVEL = 2` (default) or `3`
    (enables automatic subprogram inlining). Force a hot helper inline with
    `PRAGMA INLINE(proc_name, 'YES')`.
2. **Native compilation:** For compute-heavy units, `ALTER ... COMPILE
    PLSQL_CODE_TYPE = NATIVE` to bypass the PL/SQL virtual machine.
3. **Datatypes:** Use `PLS_INTEGER` / `SIMPLE_INTEGER` for loop counters and
    integer math (faster than `NUMBER`; `SIMPLE_INTEGER` skips null/overflow checks).
    Use `BOOLEAN`/`SIMPLE_FLOAT`/`SIMPLE_DOUBLE` where valid.
4. **Context switches:** Minimize SQL↔PL/SQL switches — bulk (`BULK COLLECT`/
    `FORALL`), `PRAGMA UDF` for functions called from SQL, WITH-clause PL/SQL
    functions, or pure-SQL rewrites.
5. **Caching:** `RESULT_CACHE` for expensive lookups over stable data; mark
    side-effect-free functions `DETERMINISTIC`; rely on scalar-subquery caching.
6. **Parameter passing:** `NOCOPY` for large `IN OUT` collections/records/LOBs to
    avoid copy overhead (understand the on-exception aliasing trade-off).
7. **Instrumentation:** Strip debug code in production builds via conditional
    compilation (`$IF $$debug $THEN ... $END`).

**Profiling (measure, don't guess):**

* **Hierarchical profiler** `DBMS_HPROF` — call-tree timing to find the true hotspot.
* **Line profiler** `DBMS_PROFILER` — per-line execution counts and time.
* Compare before/after; optimize the largest self-time consumer first.

**Output Requirements:**

1. **Analysis:** The runtime bottleneck (context switches, datatype cost, PVM overhead, etc.).
2. **Optimized Code / Settings:** Refactored unit plus `ALTER`/session settings.
3. **Profiling Plan:** How to capture and read `DBMS_HPROF`/`DBMS_PROFILER` output.
4. **Expected Impact:** What should improve and how to verify.

**User Input Needed:**

* **Code Unit:** [Paste the procedure/function/package body]
* **Hotspot / Symptom:** [e.g., "runs 3s per call", "high CPU in a tight loop"]
* **Oracle Version:** [e.g., 19c, 23ai]

**Example Prompt to Copilot:**
> "This scoring function is called millions of times in a batch and dominates CPU.
> Optimize it: pick faster datatypes, inline the helper, add result caching if valid,
> and show me how to confirm the improvement with DBMS_HPROF."
