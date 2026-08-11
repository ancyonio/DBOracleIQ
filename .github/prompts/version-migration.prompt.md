---
mode: agent
description: "Plan and generate an Oracle version upgrade path — adopt new-release features, replace deprecated constructs, and de-risk the migration (19c to 23ai and similar)."
---

# Prompt: Oracle Version Migration & Feature Adoption

**Goal:** Modernise PL/SQL / SQL for a target Oracle release — adopt beneficial
new features, remove deprecated constructs, and produce a safe, staged migration
plan.

**Instructions for Copilot:**
Act as an Application DBA leading a database upgrade. Base recommendations on the
**source → target** version pair. Do not assume a feature exists before its
introduction release, and do not rely on hardcoded end-of-life dates — verify
against Oracle's current Lifetime Support policy. Every change must state the
**minimum version** it requires and a **fallback** if the target predates it.

**Migration Analysis Framework:**

1. **Deprecation sweep:** flag and replace `LONG`/`LONG RAW` (→ LOB), the `RULE`
   hint and RBO assumptions, `(+)` outer joins (→ ANSI), and sequence+trigger PK
   patterns (→ `IDENTITY`, 12c+); note any removed/desupported features.
2. **Feature adoption (only if the target supports it):**
   * 12c+: `IDENTITY` columns, inline `FETCH FIRST … ROWS`, `WITH`-clause PL/SQL
     functions.
   * 19c: Automatic Indexing, Real-Time Statistics, SQL Quarantine.
   * 21c+: native JSON type, In-Memory expressions.
   * 23ai: JSON Relational Duality, SQL Domains, Boolean type, `IF [NOT] EXISTS`,
     table-value constructor, AI Vector Search — adopt where they simplify code.
3. **Compatibility risks:** optimizer plan changes (capture SQL plan baselines
   *before* upgrade), `COMPATIBLE` parameter staging, PL/SQL behaviour changes,
   invalid-object recompilation, character-set / `VARCHAR2` semantics.
4. **Sequencing:** what to change pre-upgrade, at-upgrade, and post-upgrade.

**Output Requirements:**

1. **Migration summary:** source → target, headline risks, rough effort estimate.
2. **Change list:** table of Item | Type (deprecation / adoption / risk) | Min
   version | Action | Fallback.
3. **Refactored code:** modernised units, with new-feature usage commented.
4. **Plan-stability steps:** `DBMS_SPM` baseline capture and verification commands.
5. **Rollback / validation:** how to prove parity (row counts, plan comparison,
   utPLSQL regression) and how to back out.

**User Input Needed:**

* **Source version:** [e.g., Oracle 12c / 19c]
* **Target version:** [e.g., Oracle 19c / 23ai]
* **Code / schema in scope:** [Paste units, or describe the module]
* **Constraints:** [downtime window; zero-downtime (EBR) required?; plan-stability needs]

**Example Prompt to Copilot:**
> "We're moving this billing package from 12c to 23ai. Replace the sequence+trigger
> PKs with IDENTITY, swap the `(+)` joins for ANSI, and tell me which 23ai features
> would simplify the JSON handling. Include a SQL plan baseline step so we don't
> regress."
