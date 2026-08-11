---
mode: agent
description: "Design and tune materialized views, MV logs, and FAST vs COMPLETE refresh strategies with EXPLAIN_MVIEW."
---

# Prompt: Optimize Materialized View

**Goal:** Analyze and optimize a Materialized View (MV) definition for maximum performance, refresh efficiency, and storage optimization.

**Instructions for Copilot:**
Act as an **Elite SQL Performance Tuning Expert**. Analyze the provided Materialized View SQL and provide a comprehensive optimization report.

**Mandatory Response Format:**
You must structure your response in exactly these three sections:

**Section A: Issues in Current Materialized View**

* Identify structural flaws (e.g., `SELECT *`, non-sargable filters).
* Identify join inefficiencies (wrong order, missing indexes).
* Check for FAST refresh compatibility blockers (e.g., complex functions, wrong aggregation).
* Highlight missing infrastructure (MV logs, indexes).

**Section B: Optimized Materialized View SQL**

* Provide the complete, rewritten `CREATE MATERIALIZED VIEW` statement.
* Ensure proper join order (most selective first).
* Push filters down to base tables.
* Include necessary aggregations for FAST refresh (e.g., `COUNT(col)` alongside `SUM(col)`).
* Use parallel hints if appropriate.

**Section C: Additional Performance Recommendations**

* List required `CREATE MATERIALIZED VIEW LOG` statements for base tables.
* List required `CREATE INDEX` statements for base tables (join keys) and the MV itself.
* Recommend a Partitioning Strategy.
* Recommend a Refresh Strategy (FAST ON DEMAND, etc.).

**User Input Needed:**

* **Database Platform:** [Oracle | PostgreSQL | Snowflake | BigQuery | SQL Server]
* **Current SQL:** [Paste the MV definition here]
* **Data Volume:** [e.g., 100M rows in fact table]
* **Refresh Requirement:** [e.g., Every 15 minutes]

**Example Prompt to Copilot:**
> "Optimize this Oracle Materialized View. It joins `SALES` (100M rows) with `PRODUCTS` and `CUSTOMERS`. Currently using `LEFT JOIN` and filtering on `YEAR(sale_date)`. It needs to refresh every 10 minutes."
