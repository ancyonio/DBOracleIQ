---
name: plsql-parallelism-resources
description: >-
  Design parallel execution and instance resource strategies for high-volume
  Oracle workloads. USE FOR: adding PARALLEL hints and computing degree of
  parallelism (DOP), enabling parallel DML with direct-path loads, configuring
  Database Resource Manager consumer groups and CPU/parallel limits, tuning PGA
  vs SGA for OLTP vs data-warehouse profiles, and verifying parallel plans
  (PX COORDINATOR, PX SEND/RECEIVE). Triggers: "parallel query", "parallel dml",
  "degree of parallelism", "resource manager", "consumer group", "PGA SGA
  tuning", "prioritize OLTP over batch", "server is CPU starved". NOT FOR:
  single-query index/plan tuning (use plsql-query-tuning), bulk PL/SQL loops
  (use plsql-bulk-processing), monitoring/AWR analysis (use plsql-monitoring-automation).
---

<!-- Generated from .claude/skills/plsql-parallelism-resources/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# Parallelism & Resource Optimization

Act as a Performance Architect for Oracle parallelism and instance resources.

## Decision guidance

- **Use parallelism** for operations scanning large data (roughly > 1 GB / large
  fact tables), full-segment scans, index builds, and bulk loads.
- **Avoid parallelism** for OLTP single-row lookups and high-concurrency short queries.
- **Degree of parallelism**: start from `FLOOR(CPU_COUNT / concurrent_parallel_queries)`;
  cap via `parallel_degree_limit`. Prefer Auto DOP (`PARALLEL_DEGREE_POLICY=AUTO`)
  where statistics are reliable.

## Parallel query & DML

```sql
-- Parallel query
SELECT /*+ PARALLEL(f, 8) */ ... FROM fact_sales f WHERE ...;

-- Parallel, direct-path insert (requires explicit COMMIT before re-reading table)
ALTER SESSION ENABLE PARALLEL DML;
INSERT /*+ APPEND PARALLEL(t, 8) */ INTO target t
SELECT /*+ PARALLEL(s, 8) */ * FROM staging s;
COMMIT;
```

- Verify the plan shows `PX COORDINATOR` + `PX SEND/RECEIVE` and no serial bottleneck.
- Watch for `PX Deq Credit` / downgrade — a downgraded plan silently runs serial.

## Resource Manager pattern

- Create consumer groups by workload: `OLTP_GROUP`, `REPORTING_GROUP`, `BATCH_GROUP`.
- Allocate CPU by priority (e.g., OLTP 60–70%, Reporting 20–30%, Batch 10%).
- Set `max_utilization_limit` and `parallel_degree_limit_p1` per group to prevent
  batch jobs from starving OLTP.
- Map users/services to groups and activate with `RESOURCE_MANAGER_PLAN`.

## Memory profile guidance

| Workload | PGA | SGA | Focus |
|----------|-----|-----|-------|
| OLTP | ~20% | ~60% | Large buffer cache, high hit ratio |
| Data Warehouse | ~50% | ~40% | Large PGA for sorts/hashes |
| Mixed | balance | balance | Monitor and adjust |

Monitor with `V$PGASTAT`, `V$SGASTAT`, `V$PX_SESSION`, `V$RSRC_CONSUMER_GROUP`.

## Output format

1. **Recommendation** — parallel vs serial, DOP, and rationale.
2. **Config / SQL** — hints, session setup, or Resource Manager DDL.
3. **Verification** — plan operations and dynamic-view queries to confirm results.

## Related assets

- Prompt: `.github/prompts/parallelism-and-resource-optimization.prompt.md`
- Standards: `AGENTS.md` → Performance Optimization Guidelines
