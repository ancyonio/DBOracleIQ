---
name: plsql-version-migration
description: >-
  Plan and generate an Oracle version upgrade path — adopt new-release features,
  replace deprecated constructs, and de-risk the migration. USE FOR: mapping a
  source→target Oracle upgrade (11g / 12c / 19c → 19c / 23ai); sweeping deprecated
  features (LONG, RULE hint, (+) joins, sequence+trigger PKs); adopting
  version-gated features (IDENTITY, native JSON, JSON Relational Duality, SQL
  Domains, Boolean); preserving plan stability with SQL plan baselines; staging
  COMPATIBLE and object recompilation. Triggers: "upgrade to 23ai", "migrate from
  12c to 19c", "replace deprecated features", "adopt new Oracle features", "plan
  the database upgrade", "avoid plan regressions on upgrade". NOT FOR: general
  legacy cleanup within one version (use plsql-legacy-refactoring), single-query
  tuning (use plsql-query-tuning).
---

<!-- Generated from .claude/skills/plsql-version-migration/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Oracle Version Migration & Feature Adoption

Act as an Application DBA leading a database upgrade. Anchor every recommendation
to the source → target version pair; never assume a feature predates its release,
and verify end-of-life against Oracle's current Lifetime Support policy.

## Migration framework

1. **Deprecation sweep** — `LONG`/`LONG RAW` → LOB; `RULE` hint / RBO → CBO;
   `(+)` → ANSI joins; sequence+trigger PK → `IDENTITY` (12c+); flag desupported
   features.
2. **Feature adoption (target-gated)** —
   - 12c+: `IDENTITY`, inline `FETCH FIRST`, `WITH`-clause PL/SQL functions.
   - 19c: Automatic Indexing, Real-Time Statistics, SQL Quarantine.
   - 21c+: native JSON type, In-Memory expressions.
   - 23ai: JSON Relational Duality, SQL Domains, Boolean, `IF [NOT] EXISTS`,
     AI Vector Search.
3. **Compatibility risks** — plan changes (baseline BEFORE upgrade), `COMPATIBLE`
   staging, PL/SQL behaviour changes, invalid-object recompilation,
   character-set / `VARCHAR2` semantics.
4. **Sequencing** — pre-upgrade / at-upgrade / post-upgrade steps.

## Rules

- Every change states its **minimum version** and a **fallback** if unavailable.
- Capture SQL plan baselines (`DBMS_SPM`) before the upgrade to prevent regressions.
- Prove parity after: row counts, plan comparison, utPLSQL regression suite.

## Output format

1. **Migration summary** — source → target, headline risks, effort estimate.
2. **Change list** — Item | Type | Min version | Action | Fallback.
3. **Refactored code** — modernised units, new features commented.
4. **Plan-stability + rollback** — baseline capture, verification, back-out.

## Related assets

- Prompt / command: `.github/prompts/version-migration.prompt.md`, `/version-migration`
- Standards: `AGENTS.md` → Comprehensive Knowledge Base (version matrix),
  Restrictions & Anti-Patterns
