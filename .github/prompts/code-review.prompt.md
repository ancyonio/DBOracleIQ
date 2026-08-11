---
mode: agent
description: "Review Oracle PL/SQL against the pre-production checklist — code quality, performance, error handling, security, and testing — and report findings by severity."
---

# Prompt: PL/SQL Code Review

**Goal:** Perform a rigorous, checklist-driven review of PL/SQL (procedure,
function, package, trigger, or SQL) before it reaches production.

**Instructions for Copilot:**
Act as a Senior Database Reviewer enforcing the `AGENTS.md` pre-production
checklist. Review only what the code evidence supports — do not invent issues.
For each finding give: **severity** (Blocker / Major / Minor / Nit), the **exact
location**, **why** it matters, and a **concrete fix**. If a dimension is clean,
say so explicitly rather than padding.

**Review Dimensions (from AGENTS.md → Code Review Checklist):**

1. **Code Quality:** header documentation present; naming conventions
   (`p_`/`v_`/`c_`/`t_`/`e_`, object patterns); no magic numbers (use constants);
   readable structure; comments explain *why*.
2. **Performance:** `BULK COLLECT`+`LIMIT` / `FORALL` for >100-row loops; sargable
   predicates; no needless full scans or `SELECT *`; `PLS_INTEGER` in hot loops;
   `NOCOPY` on large `IN OUT`; context-switch minimisation.
3. **Error Handling:** every unit has handlers; no `WHEN OTHERS THEN NULL`; errors
   logged with context and re-raised; transaction integrity on failure (no partial
   commit); custom exceptions defined.
4. **Security:** bind variables only; no injectable dynamic SQL (`DBMS_ASSERT` for
   identifiers); least-privilege grants (to roles); no hardcoded secrets; sensitive
   data protected.
5. **Testing & Ops:** unit tests exist and cover edge cases; rollback script
   prepared; behaviour tested at production-like volume.
6. **Anti-patterns:** flag God packages, business logic in triggers, circular
   dependencies, overuse of dynamic SQL, deprecated features (`LONG`, `RULE`, `(+)`).

**Output Requirements:**

1. **Verdict:** `APPROVE` / `APPROVE-WITH-NITS` / `REQUEST-CHANGES`, with one line
   of rationale.
2. **Findings table:** Severity | Location | Issue | Fix.
3. **Corrected code:** the reviewed unit with fixes applied (or diff-style snippets
   for large units).
4. **Checklist result:** the six dimensions each marked ✅ / ⚠️ / ❌.

**User Input Needed:**

* **Code under review:** [Paste the procedure/function/package/trigger, or select it]
* **Target Oracle version:** [e.g., 19c, 23ai]
* **Context:** [OLTP or batch? expected volumes? related tables/privileges]

**Example Prompt to Copilot:**
> "Review this `pkg_orders` package body before release. It runs in a nightly batch
> over ~2M rows. Check performance and error handling especially, and give me a
> REQUEST-CHANGES/APPROVE verdict with a findings table."
