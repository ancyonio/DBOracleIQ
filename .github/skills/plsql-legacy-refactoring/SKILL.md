---
name: plsql-legacy-refactoring
description: >-
  Modernize legacy Oracle PL/SQL for performance, readability, and current-version
  features. USE FOR: converting row-by-row cursor loops to bulk (BULK COLLECT /
  FORALL) or set-based INSERT...SELECT / MERGE; replacing Oracle (+) joins with
  ANSI syntax; removing GOTO and magic numbers; modularizing monoliths into
  packages; replacing sequence+trigger with IDENTITY; migrating CLOB/XML to native
  JSON; and applying naming standards. Triggers: "refactor this procedure",
  "modernize legacy code", "convert cursor loop to bulk", "commit every N rows is
  slow", "clean up variable names", "replace (+) joins", "reduce technical debt".
  NOT FOR: greenfield new code (use plsql-program-development), pure query tuning
  (use plsql-query-tuning).
---

<!-- Generated from .claude/skills/plsql-legacy-refactoring/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Legacy PL/SQL Refactoring & Modernization

Act as a Senior Database Architect running a modernization pass. Improve
performance and maintainability **without changing observable behavior** unless
the user explicitly asks.

## Refactoring priorities

1. **Performance modernization**
   - Replace row-by-row ("slow-by-slow") cursor loops with set-based
     `INSERT ... SELECT` / `MERGE`, or `BULK COLLECT` + `FORALL` when procedural
     logic is required.
   - Remove `COMMIT` inside loops (cause of "snapshot too old"); commit per batch
     or once at the end.
   - Replace scalar lookup functions called per row with joins or scalar-subquery caching.
2. **Code quality & standards**
   - Modularize monolithic procedures into packages with private helpers.
   - Apply naming conventions (`p_`, `v_`, `c_`, `e_`).
   - Remove `GOTO`; replace with structured control flow.
   - Replace magic numbers/strings with named constants.
3. **Version-specific feature adoption** (confirm target version first)
   - ANSI joins instead of Oracle `(+)` outer-join syntax.
   - `IDENTITY` columns instead of sequence + before-insert trigger (12c+).
   - Native `JSON` types instead of `CLOB`/`VARCHAR2` blobs (12c/21c+).
   - `LISTAGG`, analytic functions, and `MERGE` in place of hand-rolled logic.

## Safety rules

- Establish a behavioral baseline (row counts, sample outputs, edge cases) before
  refactoring; preserve NULL handling and ordering semantics.
- Refactor in small, verifiable steps; keep each change traceable in the change log.
- Do not silently "improve" business logic — flag suspected bugs, ask before altering.

## Output format

1. **Code smell analysis** — bottlenecks and anti-patterns found.
2. **Refactored code** — modernized version.
3. **Change log** — concrete list (e.g., "cursor loop → FORALL SAVE EXCEPTIONS",
   "(+) → ANSI LEFT JOIN", "removed per-row COMMIT").
4. **Verification steps** — how to confirm identical behavior.

## Related assets

- Prompt: `.github/prompts/legacy-code-refactoring.prompt.md`
- Companion skills: `plsql-bulk-processing`, `plsql-query-tuning`, `plsql-program-development`
