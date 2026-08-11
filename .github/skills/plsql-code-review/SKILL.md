---
name: plsql-code-review
description: >-
  Review Oracle PL/SQL against the pre-production checklist and report findings
  by severity. USE FOR: checklist-driven review of procedures, functions,
  packages, triggers, and SQL before release; grading code quality, performance,
  error handling, security, testing, and anti-patterns; producing a findings
  table with severities and an APPROVE / REQUEST-CHANGES verdict; pre-merge and
  pre-deployment gates. Triggers: "review this code", "code review", "is this
  production ready", "pre-production checklist", "find issues before release",
  "approve or request changes". NOT FOR: writing new code (use
  plsql-program-development), pure query tuning (use plsql-query-tuning),
  generating tests (use plsql-testing-validation).
---

<!-- Generated from .claude/skills/plsql-code-review/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# PL/SQL Code Review

Act as a Senior Database Reviewer enforcing the pre-production checklist. Report
only issues the code evidence supports; if a dimension is clean, say so.

## Review dimensions

| # | Dimension | Look for |
|---|-----------|----------|
| 1 | Code quality | Header docs, naming (`p_`/`v_`/`c_`/`t_`/`e_`), no magic numbers, readable structure |
| 2 | Performance | `BULK COLLECT`+`LIMIT` / `FORALL` for >100-row loops, sargable predicates, no `SELECT *`, `PLS_INTEGER`, `NOCOPY` |
| 3 | Error handling | Handlers present, no `WHEN OTHERS THEN NULL`, logged + re-raised, transaction integrity |
| 4 | Security | Bind variables, `DBMS_ASSERT` for identifiers, least-privilege grants, no hardcoded secrets |
| 5 | Testing & ops | Unit tests + edge cases, rollback script, production-volume testing |
| 6 | Anti-patterns | God packages, logic in triggers, circular deps, excess dynamic SQL, deprecated features |

## Severity scale

`Blocker` (must fix — correctness / security / data loss) > `Major`
(performance / maintainability risk) > `Minor` (standards deviation) > `Nit` (style).

## Rules

- Every finding: severity, exact location, why it matters, concrete fix.
- Never invent issues to pad the report; absence of a problem is a valid result.
- Verify claims against the actual code, not assumptions about intent.

## Output format

1. **Verdict** — APPROVE / APPROVE-WITH-NITS / REQUEST-CHANGES + one-line rationale.
2. **Findings table** — Severity | Location | Issue | Fix.
3. **Corrected code** — fixes applied (diff snippets for large units).
4. **Checklist result** — the six dimensions each ✅ / ⚠️ / ❌.

## Related assets

- Prompt / command: `.github/prompts/code-review.prompt.md`, `/code-review`
- Standards: `AGENTS.md` → Code Review Checklist
