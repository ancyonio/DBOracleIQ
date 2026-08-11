---
mode: agent
description: "Tune parallel query and DML, Resource Manager plans, and PGA/SGA memory for throughput."
---

# Prompt: Parallelism & Resource Optimization

**Goal:** Design and implement parallel execution strategies and resource management policies for high-performance Oracle workloads.

**Instructions for Copilot:**
Act as a Performance Architect specializing in Oracle parallelism and resource optimization.

**Key Concepts & Standards:**

1. **Parallelism Decision Matrix:**
    * Use parallel execution for operations scanning > 1GB of data.
    * Avoid parallelism for OLTP single-row lookups.
    * Calculate degree: `FLOOR(CPU_COUNT / CONCURRENT_QUERIES)`.

2. **Resource Manager Principles:**
    * Allocate CPU percentages based on workload priority (OLTP > Reporting > Batch).
    * Set `max_utilization_limit` to prevent resource starvation.
    * Use `parallel_degree_limit_p1` to control parallel workers per group.

3. **Memory Tuning Guidelines:**
    * **OLTP**: PGA=20%, SGA=60% (high buffer cache).
    * **Data Warehouse**: PGA=50%, SGA=40% (high PGA for sorts/hashes).
    * Monitor `V$PGASTAT` and `V$SGASTAT` for actual usage.

---

## Scenario A: Enable Parallel Execution

**Task:** Convert a slow sequential query to use parallel execution.

**Action:**

* Analyze table size and cardinality.
* Add `PARALLEL` hint with calculated degree.
* Verify execution plan shows `PX COORDINATOR` and `PX SEND/RECV` operations.

**User Input Needed:**

* **Query:** [Paste the slow SQL]
* **Table Size:** [e.g., 50GB fact table]
* **CPU Count:** [e.g., 16 cores]

**Example Prompt to Copilot:**
> "This query scans a 100GB fact table and takes 10 minutes. The server has 32 cores. Add parallel execution with optimal degree and verify the plan."

---

## Scenario B: Configure Resource Manager

**Task:** Create a resource plan to prioritize OLTP over batch jobs.

**Action:**

* Create consumer groups: `OLTP_GROUP`, `REPORTING_GROUP`, `BATCH_GROUP`.
* Create resource plan with CPU allocation (e.g., 60% OLTP, 30% Reporting, 10% Batch).
* Set `max_utilization_limit` and `parallel_degree_limit_p1`.
* Assign users to groups and activate the plan.

**User Input Needed:**

* **Workload Types:** [OLTP, Reporting, Batch, etc.]
* **Priority Levels:** [e.g., OLTP=Highest, Batch=Lowest]
* **Users/Schemas:** [Which users belong to which group]

**Example Prompt to Copilot:**
> "Create a resource plan where OLTP users get 70% CPU, reporting gets 20%, and batch jobs get 10%. OLTP should have a max parallel degree of 4, batch can use up to 16."

---

## Scenario C: Tune Memory Pools (PGA/SGA)

**Task:** Optimize memory allocation for a mixed workload (OLTP + Reporting).

**Action:**

* Query `V$PGASTAT` and `V$SGASTAT` to assess current usage.
* Set `PGA_AGGREGATE_TARGET` and `SGA_TARGET` based on workload profile.
* Calculate buffer cache hit ratio and shared pool efficiency.
* Provide monitoring queries to track improvements.

**User Input Needed:**

* **Total RAM:** [e.g., 64GB]
* **Workload Type:** [OLTP / Data Warehouse / Mixed]
* **Current Issues:** [e.g., "High physical reads", "PGA OOM errors"]

**Example Prompt to Copilot:**
> "The server has 128GB RAM. We run 70% OLTP and 30% reporting. Currently, buffer cache hit ratio is 85%. Tune PGA and SGA for better performance."

---

## Scenario D: Parallel DML Operations

**Task:** Implement parallel INSERT/UPDATE/DELETE for bulk operations.

**Action:**

* Enable `PARALLEL DML` for the session.
* Add `PARALLEL` and `APPEND` hints (for inserts).
* Handle commit requirements (parallel DML requires explicit commit).
* Monitor `V$PX_SESSION` to verify parallel workers.

**User Input Needed:**

* **Operation Type:** [INSERT / UPDATE / DELETE]
* **Data Volume:** [e.g., 10 million rows]
* **Target Table:** [Partitioned or non-partitioned]

**Example Prompt to Copilot:**
> "Write a parallel INSERT to load 5 million rows from staging to production. Use direct-path and parallel degree 8. Include session setup and commit."

---

## Monitoring Queries

**Standard Checks:**

```sql
-- Check parallel execution activity
SELECT * FROM V$PX_SESSION WHERE qcsid = SYS_CONTEXT('USERENV', 'SID');

-- View resource consumer group stats
SELECT consumer_group_name, consumed_cpu_time, cpu_wait_time 
FROM V$RSRC_CONSUMER_GROUP;

-- Monitor PGA usage by session
SELECT sid, username, pga_used_mem, pga_alloc_mem 
FROM V$SESSION s JOIN V$PROCESS p ON s.paddr = p.addr
ORDER BY pga_alloc_mem DESC;
```

---

## Anti-Patterns to Avoid

❌ **Over-Parallelization:** Setting degree too high causes thrashing.  
❌ **No Resource Limits:** Allows one query to consume all CPU.  
❌ **Static Parallel Degree on Tables:** Use query-level hints instead.  
❌ **Ignoring Memory Pressure:** Parallel queries need sufficient PGA.
