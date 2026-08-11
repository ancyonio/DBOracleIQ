# GitHub Copilot Oracle PL/SQL Optimization Playbook

> **Your Guide to Enterprise-Grade Database Development with AI**

---

## 📖 Introduction

This playbook is the definitive guide to using the **GitHub Copilot Oracle PL/SQL Optimization** framework. This repository is configured to transform GitHub Copilot into an expert Oracle Database Developer, DBA, and Architect.

By following this playbook, you will leverage a sophisticated system of **Custom Instructions** and **Specialized Prompts** to generate code that is:

* **Standardized**: Adheres to strict naming and coding conventions.
* **Optimized**: Built for high performance (bulk processing, indexing, execution plans).
* **Secure**: Implements "Secure by Design" principles (SQL injection prevention, least privilege).
* **Maintainable**: Includes comprehensive documentation and modular design.

---

## 🏗️ Architecture Overview

The framework consists of two main components:

### 1. The "Brain": System Instructions

* **Source of truth**: [`AGENTS.md`](../AGENTS.md) — read natively by **both** GitHub Copilot and Claude.
* **Copilot entry point**: `.github/copilot-instructions.md` (a thin pointer to `AGENTS.md`, auto-loaded by Copilot for every interaction in this repo). **Claude entry point**: `CLAUDE.md`.
* **Function**: Sets the "persona" (Expert Oracle Developer), defines coding standards (naming, error handling), and enforces rules (e.g., "Always use `NOCOPY` for large collections").
* **You do not need to attach these files.** They are always active.

### 2. The "Tools": Task-Specific Prompts

* **Location**: `.github/prompts/*.prompt.md`
* **Function**: These are specialized "lenses" for specific tasks. When you need to perform a complex operation (like tuning a query or designing a package), you attach the relevant prompt file to the chat.
* **Usage**: Open Copilot Chat -> Attach File (`+` icon) -> Select the `.prompt.md` file -> Type your request.

### 3. The "Instincts": Task-Routed Skills

* **Location**: `.github/skills/<skill-name>/SKILL.md` (Copilot) and
  `.claude/skills/<skill-name>/SKILL.md` (Claude) — the same 16 skills,
  generated from one source.
* **Function**: Each skill carries a `description` that says *when* it applies.
  Copilot loads the right one when your request matches — no manual attachment.
  Skills are read by the Copilot cloud agent, Copilot CLI, Copilot code review,
  and agent mode in VS Code/JetBrains. See [The Skills Library](#-the-skills-library).

### 4. The "Specialists": Agents

* **Location**: `.github/agents/<name>.agent.md` (Copilot custom agents) and
  `.claude/agents/<name>.md` (Claude subagents) — the same 18 specialists.
* **Function**: Independent agents with their own tool sets and remit, one per
  section of the review specification: code analysis, SQL tuning, PL/SQL
  optimisation, bulk processing, indexing, partitioning, materialized views,
  security, transactions, error handling, diagnostics, scheduling, legacy
  modernisation, version migration, AWR, ASH and regression — plus
  `oracle-review-orchestrator`, which sequences the others and owns the final
  verdict. See [The Agent Roster](#-the-agent-roster).
* **Usage**: In Copilot, pick the custom agent (or ask for it by name); in
  Claude Code, it is delegated automatically by task.

> **Generated, not duplicated.** `.github/agents/` and `.github/skills/` are
> produced from the `.claude/` sources by `scripts/sync-copilot-assets.sh`, and
> CI fails if they drift. Edit the `.claude/` copy, then run the script.

### 5. The "Evidence": Diagnostics Toolchain

* **Location**: `tools/oracle_diag/` (Python, standard library only)
* **Function**: Parses AWR/ASH reports deterministically so performance findings
  rest on **parsed** numbers rather than model recall. It validates the window,
  redacts sensitive content, ranks by % of DB Time, and correlates each `SQL_ID`
  to `file:line`. See [Scenario 5](#scenario-5-diagnosing-a-production-slowdown-from-an-awr-report).

---

## 📚 The Prompt Library

Use this reference to choose the right tool for your task.

| Task Category | Prompt File | Use Case |
|:---|:---|:---|
| **Schema Design** | `ddl-schema-management.prompt.md` | Creating tables, indexes, constraints, and sequences. |
| **Data Operations** | `dml-data-manipulation.prompt.md` | Writing complex `INSERT`, `UPDATE`, `MERGE` statements. |
| **Business Logic** | `package-development.prompt.md` | Creating modular PL/SQL packages with specs and bodies. |
| **Stored Procedures** | `stored-procedure-development.prompt.md` | Writing transactional procedures with error handling. |
| **Functions** | `function-development.prompt.md` | Creating scalar, pipelined, or table functions. |
| **Triggers** | `trigger-development.prompt.md` | Implementing auditing, validation, or compound triggers. |
| **Performance Tuning** | `sql-query-tuning.prompt.md` | Analyzing execution plans and optimizing slow SQL. |
| **PL/SQL Code Optimization** | `plsql-code-optimization.prompt.md` | Compiler optimize level, native compilation, inlining, datatypes, profiling. |
| **Parallelism & Resources** | `parallelism-and-resource-optimization.prompt.md` | Parallel execution, Resource Manager, PGA/SGA tuning. |
| **Materialized Views** | `materialized-view-optimization.prompt.md` | Designing MVs for reporting and data warehousing. |
| **Bulk Processing** | `cursor-and-bulk-processing.prompt.md` | Handling large datasets with `BULK COLLECT` and `FORALL`. |
| **Monitoring & Automation** | `monitoring-and-automation.prompt.md` | AWR/ADDM/ASH analysis, alerts, SQL plan baselines, scheduled jobs. |
| **Advanced Objects** | `advanced-db-objects.prompt.md` | External Tables, Object Types, `DBMS_SCHEDULER` jobs. |
| **Spatial Data** | `oracle-spatial-development.prompt.md` | Managing `SDO_GEOMETRY`, spatial indexes, and location queries. |
| **Text Search** | `oracle-text-search.prompt.md` | Implementing Full-Text Search, `CONTAINS` queries, and index sync. |
| **Unit Testing** | `unit-testing-and-validation.prompt.md` | Generating utPLSQL test suites, mock data, and validation scripts. |
| **Refactoring** | `legacy-code-refactoring.prompt.md` | Modernizing legacy code, converting cursors to bulk ops. |
| **Security & Debug** | `debugging-and-security.prompt.md` | Fixing errors, adding logging, and hardening security. |
| **Admin & Control** | `dcl-and-tcl-operations.prompt.md` | Managing grants, roles, transactions, and locking. |
| **Code Review** | `code-review.prompt.md` | Reviewing PL/SQL against the pre-production checklist with severity-ranked findings. |
| **Version Migration** | `version-migration.prompt.md` | Planning an Oracle upgrade: feature adoption, deprecation sweep, plan stability. |
| **AWR Analysis** | `awr-analysis.prompt.md` | Turning an AWR report into findings ranked by % of DB Time and traced to code. |
| **ASH & Blocking** | `ash-blocking-analysis.prompt.md` | Spikes AWR averaged away, blocking chains, plan-line attribution. |
| **AWR Comparison** | `awr-period-comparison.prompt.md` | Regression vs workload growth; before/after proof for a change. |
| **Index Strategy** | `index-strategy-review.prompt.md` | Justifying (or rejecting) an index with workload evidence. |

---

## 🤖 The Agent Roster

Agents are the **specialists**. Each owns one review domain, carries its own
tool set and hand-off rules, and refuses to answer outside its evidence.

| Agent | Use it for |
|:---|:---|
| `oracle-review-orchestrator` | Anything needing more than one lens — it sequences the rest and owns the verdict |
| `oracle-code-analyst` | "What does this package touch?", dependency graph, blast radius, anti-pattern sweep |
| `oracle-sql-tuner` | One slow statement, with its runtime plan |
| `oracle-plsql-optimizer` | Context switching, compiler settings, collections, cursor handling |
| `oracle-bulk-processing-advisor` | Cursor loop → set-based or `BULK COLLECT`/`FORALL`; `LIMIT` sizing; `SAVE EXCEPTIONS` |
| `oracle-index-advisor` | Justifying or rejecting an index; finding redundant and wrongly ordered ones |
| `oracle-partitioning-advisor` | Whether to partition at all, then the scheme, pruning and index strategy |
| `oracle-mview-advisor` | Fast vs complete refresh, MV logs, query rewrite, refresh cost |
| `oracle-security-reviewer` | Injection, dynamic SQL, privileges, definer/invoker rights, sensitive data |
| `oracle-transaction-analyst` | Commit placement, locking, deadlocks, autonomous transactions, `ORA-01555` |
| `oracle-error-handling-reviewer` | Swallowed exceptions, lost backtraces, logging design, correlation IDs |
| `oracle-diagnostics-advisor` | "What evidence should I capture?", statistics strategy, SPM, licensing |
| `oracle-scheduler-analyst` | `DBMS_SCHEDULER` jobs and chains, retry, monitoring, credentials |
| `oracle-legacy-modernizer` | Brownfield refactoring that must preserve behaviour |
| `oracle-version-migration-analyst` | 11g→23ai compatibility, deprecation sweep, plan stability on upgrade |
| `oracle-awr-analyst` | An AWR report → findings ranked by % of DB Time, traced to code |
| `oracle-ash-analyst` | Spikes, blocking chains, plan-line attribution |
| `oracle-regression-analyst` | "It was fine last week"; before/after proof of a change |

> **Where to start:** if you know the domain, name the agent. If you do not,
> use `oracle-review-orchestrator` and let it route.

---

## 🧠 The Skills Library

Skills are the **auto-routed** counterpart to prompts. Each skill lives in
`.github/skills/<name>/SKILL.md` (and `.claude/skills/<name>/SKILL.md`) with a
`description` that says *when* it applies, so the agent selects it from your
request rather than you attaching it. They complement the prompt library with
optimization-first guidance.

| Skill | Auto-invoked when you ask about… |
|:---|:---|
| `plsql-query-tuning` | Slow SQL, execution plans, indexing, sargability, optimizer hints. |
| `plsql-code-optimization` | Optimize level, native compilation, inlining, fast datatypes, `DBMS_HPROF` profiling. |
| `plsql-bulk-processing` | `BULK COLLECT`, `FORALL`, cursor loops, batch/migration processing. |
| `plsql-parallelism-resources` | Parallel query/DML, Resource Manager, PGA/SGA tuning. |
| `plsql-program-development` | Procedures, functions, packages, triggers with enterprise standards. |
| `plsql-schema-dml-design` | Tables, indexes, partitioning, MERGE/upserts, materialized views. |
| `plsql-legacy-refactoring` | Modernizing legacy code, row-by-row → bulk/set-based, ANSI joins. |
| `plsql-debugging-security` | ORA- errors, logging, SQL-injection hardening, grants, transactions. |
| `plsql-testing-validation` | utPLSQL tests, mock data, reconciliation/validation scripts. |
| `plsql-monitoring-automation` | AWR/ADDM/ASH, alerts, SQL plan baselines, scheduled health checks. |
| `plsql-code-review` | Reviewing code against the pre-production checklist; severity-ranked findings and a verdict. |
| `plsql-version-migration` | Oracle upgrades: feature adoption, deprecation sweep, plan-stability, rollback. |
| `oracle-awr-analysis` | An AWR report, "why was the DB slow", DB Time, top waits, load profile, top SQL. |
| `oracle-ash-analysis` | "It hung", blocking sessions, lock contention, spikes inside a healthy-looking window. |
| `oracle-awr-period-comparison` | "It was fine last week", plan regressions, before/after proof of a change. |
| `oracle-change-risk-approval` | "Is this safe to apply", risk class, rollback plan, who must approve. |

> **Prompts vs Skills vs Agents**: Attach a **prompt** when you want to *force*
> a specific expert lens on the current conversation. Rely on **skills** for
> hands-free routing — the right one is picked as you work. Choose an **agent**
> when you want a specialist with its own tool set, remit and hand-off rules to
> own the task end to end.

---

## 🚀 Workflow Scenarios

### Scenario 1: Designing a New Schema

**Goal**: Create a new `Orders` and `OrderItems` table structure with proper constraints.

1. **Open Copilot Chat**.
2. **Attach File**: `.github/prompts/ddl-schema-management.prompt.md`.
3. **Prompt**:
    > "Create a schema for an E-commerce Order system. I need an Orders table and an OrderItems table. Include primary keys, foreign keys, and an index on the Order Date. Ensure standard naming conventions."
4. **Result**: Copilot will generate DDL with:
    * `CREATE TABLE` statements with storage clauses.
    * Properly named constraints (`pk_orders`, `fk_order_items_order_id`).
    * Comments on tables and columns.

### Scenario 2: Writing Complex Business Logic

**Goal**: Create a package to process monthly payroll.

1. **Open Copilot Chat**.
2. **Attach File**: `.github/prompts/package-development.prompt.md`.
3. **Prompt**:
    > "Create a package `pkg_payroll` to calculate monthly salaries. It needs a procedure `process_monthly_payroll` that takes a department ID. It should calculate tax, update the salary history, and log the action."
4. **Result**: Copilot will generate:
    * A Package Specification with public types and exceptions.
    * A Package Body with private helper functions.
    * Standard error handling (`error_handler_pkg`).
    * Transaction control.

### Scenario 3: Optimizing Slow SQL

**Goal**: Fix a slow query that joins 5 tables.

1. **Open Copilot Chat**.
2. **Attach File**: `.github/prompts/sql-query-tuning.prompt.md`.
3. **Select Code**: Highlight the slow SQL query in your editor.
4. **Prompt**:
    > "Analyze this query for performance issues. It runs slowly on large datasets. Suggest optimizations."
5. **Result**: Copilot will provide:
    * **Analysis**: Identifying missing indexes, Cartesian products, or non-sargable filters.
    * **Optimized SQL**: Rewritten query using hints or better join structures.
    * **Recommendations**: Suggested indexes or statistics gathering.

### Scenario 4: Bulk Data Migration

**Goal**: Move 1 million rows from a staging table to production.

1. **Open Copilot Chat**.
2. **Attach File**: `.github/prompts/cursor-and-bulk-processing.prompt.md`.
3. **Prompt**:
    > "Write a procedure to migrate data from `stg_sales` to `fact_sales`. Use bulk processing with a limit of 5000 rows per batch. Handle exceptions using `SAVE EXCEPTIONS`."
4. **Result**: Copilot will generate:
    * A procedure using `BULK COLLECT` and `FORALL`.
    * `LIMIT` clause for memory management.
    * `SQL%BULK_EXCEPTIONS` handling for row-level errors.

### Scenario 5: Diagnosing a Production Slowdown from an AWR Report

**Goal**: Users reported timeouts between 09:10 and 09:40. Find out why, and
what to change.

1. **Pick a usable window** (do not just grab yesterday's daily report):

   ```sql
   @sql/diagnostics/snapshot_window.sql '2026-08-10 09:00:00' '2026-08-10 10:00:00'
   ```

   It flags an instance restart, a snapshot gap, or a window too long to localise
   the incident.

2. **Generate the report** (`@?/rdbms/admin/awrrpt.sql`, or `awrgrpt.sql` for RAC)
   and save it next to the code.

3. **Parse it — never paste it into chat**:

   ```bash
   cd tools
   python -m oracle_diag analyze ../diagnostics/awrrpt_1_48120_48121.html \
       --repo .. --problem-window '2026-08-10 09:10..2026-08-10 09:40'
   ```

4. **Read the verdict first.** If the window is unrepresentative the tool exits
   `2` and says so instead of guessing — go back to step 1.

5. **Work the ranked findings.** Each one names its AWR section, its % of DB
   Time, the `file:line` it maps to, its risk and confidence, and the validation
   that would prove the fix. Example output:

   > `log file sync` = 41.2% of DB Time; `user commits` = 486,190 →
   > `pkg_billing.pkb:19` (`PKG_BILLING.APPLY_CHARGES`) — COMMIT inside a cursor
   > loop → replace with `BULK COLLECT ... LIMIT` + `FORALL` and one commit per
   > batch. Risk MEDIUM (transaction boundary changes).

6. **Resolve what AWR averaged away** with ASH:

   ```bash
   python -m oracle_diag ash ../diagnostics/ashrpt_1_48120_48121.html
   ```

7. **Prove the fix** after deployment:

   ```bash
   python -m oracle_diag compare before.html after.html --repo ..
   ```

   Per-execution normalisation separates a real improvement from a quieter day.

> The tool refuses to produce recommendations from ratios (Buffer Hit %, Soft
> Parse %), excludes idle events from ranking, and always ends with **"Not
> Determinable From This AWR"** — say what the evidence cannot tell you.

---

## 💡 Best Practices for Prompting

1. **Be Specific**: The more detail you provide about the *business logic*, the better the code. The *technical standards* are already handled by the system prompt.
    * *Bad*: "Make a function."
    * *Good*: "Create a function `calculate_discount` that takes `customer_id` and `amount`. If the customer is 'VIP', give 10% off. Return the final amount."

2. **Iterate**: Copilot is a pair programmer.
    * Generate the initial code.
    * Review it against your specific needs.
    * Ask for refinements: "Add logging to this," or "Make the exception handling more granular."

3. **Review the "Analysis"**: Most prompts are designed to give you an **Analysis** section before the code. Read this! It explains *why* Copilot made certain design choices.

4. **Use the Right Prompt**: While the general system prompt is powerful, attaching the specific `.prompt.md` file activates a specialized "Expert Persona" that knows deep details about that specific topic (e.g., the MV prompt knows about `REFRESH FAST` rules that the general prompt might gloss over).

---

## 🔧 Maintenance

* **Updating Standards**: If your team's coding standards change (e.g., new naming convention), update [`AGENTS.md`](../AGENTS.md) — the shared source of truth. This instantly updates behavior for both Copilot and Claude everywhere.
* **New Patterns**: If you discover a new optimization technique, add it to the relevant `.prompt.md` file or the main instructions to "teach" Copilot permanently.
* **New wait events / AWR sections**: extend `tools/oracle_diag/waits.py`
  (interpretation + code-level cause) or the section registry in
  `awr_parser.py`, and add a fixture assertion in `tools/tests/`. A parser
  change without a test is how a "parsed" number quietly becomes a guessed one.
* **New prompts**: CI enforces the section contract (`Goal`, `Act as`,
  `User Input Needed`, `Example Prompt to Copilot`) plus frontmatter with a
  `mode` and a description of at least 20 characters — run
  `bash scripts/validate-prompt-frontmatter.sh` and
  `bash scripts/validate-prompt-structure.sh` before committing.
* **New or changed skills and agents**: author them under `.claude/skills/` or
  `.claude/agents/`, add the name to the catalogue in `AGENTS.md` (CI requires
  it — an asset nobody can find is an asset nobody uses), then regenerate the
  Copilot copies:

  ```bash
  bash scripts/sync-copilot-assets.sh
  bash scripts/validate-skills-and-agents.sh
  ```

  Never hand-edit anything under `.github/agents/` or `.github/skills/` — it is
  generated, and `sync-copilot-assets.sh --check` will fail the build.
