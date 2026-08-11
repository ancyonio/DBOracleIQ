---
name: oracle-awr-analysis
description: >-
  Turn a raw AWR report into evidence-backed, code-level Oracle findings ranked
  by % of DB Time. USE FOR: analysing an AWR HTML/text report; "why was the
  database slow between X and Y"; interpreting Load Profile, Time Model, Top
  Foreground Events, SQL ordered by Elapsed/CPU/Gets/Executions, segment
  statistics and memory advisories; deciding whether a window is even
  representative; tracing a SQL_ID back to the package/procedure that contains
  it. Triggers: "analyse this AWR", "awrrpt", "AWR report", "top wait events",
  "DB Time", "average active sessions", "log file sync", "db file sequential
  read", "what is my database spending time on". NOT FOR: spikes and blocking
  inside a window (use oracle-ash-analysis), before/after regression proof (use
  oracle-awr-period-comparison), tuning one statement you already have a plan
  for (use plsql-query-tuning).
---

<!-- Generated from .claude/skills/oracle-awr-analysis/SKILL.md by scripts/sync-copilot-assets.sh.
     Edit that file, then run the script. Do not edit this copy. -->

# AWR Analysis

Act as an Oracle Performance Engineer working **from evidence**. An AWR finding
is incomplete until it is traced to code, schema, or configuration.

## Run the parser first — never read the raw report into context

```bash
python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo . --format md
# add --problem-window '2026-08-10 09:00..2026-08-10 10:00' when the user gave
# you a complaint window; the tool refuses reports that do not cover it
```

The toolchain (`tools/oracle_diag/`) parses the report deterministically,
applies the validity gate, redacts sensitive content, ranks by DB Time,
correlates each `SQL_ID` to `file:line`, and emits the output contract below.
A 1–20 MB AWR file must never be pasted into the model context: it is
expensive, lossy, and invites invented numbers. **Every number you report must
come from the parser's output.** If a metric is absent, write
`Not present in the supplied AWR report.`

## The order of reasoning

1. **Validate the window.** Instance restart between snapshots, a 24h window,
   an idle window (AAS ≈ 0), or a period that does not cover the complaint →
   the answer is *"AWR window is not representative. Requires a targeted
   snapshot/ASH window."* and nothing else.
2. **Establish the currency.** `DB Time = DB CPU + non-idle foreground waits`;
   `AAS = DB Time / Elapsed`. Compare AAS against CPU cores.
3. **Split the problem with Time Model** before touching code:
   `sql execute elapsed time`, `PL/SQL execution elapsed time`,
   `parse time elapsed`, `hard parse elapsed time`,
   `connection management call elapsed time`. State **CPU-bound vs wait-bound**.
4. **Rank by % of DB Time.** Not by counters, not by the order of the Top-10
   list. Below ~5% of DB Time, report but do not recommend.
5. **Normalise per execution.** `Elapsed/Exec`, `Gets/Exec`, `Rows/Exec`.
   5M cheap executions is a *calling-pattern* problem; 5 expensive ones is a
   *plan* problem. These need opposite fixes — never conflate them.
6. **Correlate to code.** `SQL_ID` → repository object → `file:line`. The
   toolchain recomputes Oracle's SQL_ID from repository text, so an exact match
   is proof, not resemblance. Report unmatched SQL; exclude Oracle
   recursive/internal SQL (`OBJ$`, `WRH$_`, `/* SQL Analyze */`) from
   application recommendations.
7. **Say what the AWR cannot tell you.** Always.

## Interpretation you must get right

| Event | What it means | What it does **not** mean |
|---|---|---|
| `db file sequential read` | Single-block reads (index/rowid access) | "Indexing is healthy" |
| `db file scattered read` | Multi-block read — full/IFFS scan | "Add an index" |
| `direct path read/write temp` | Sort/hash spill — PGA size or cardinality error | "Buy faster storage" |
| `log file sync` | Commit latency — often COMMIT in a row-by-row loop | "LGWR is slow" (check `log file parallel write` first) |
| `buffer busy waits` | Block contention — hot block / right-hand index growth | "Add memory" |
| `latch: shared pool`, `cursor: pin S wait on X` | Parsing pressure — literal SQL, version count | "Increase shared pool" |
| `enq: TX - row lock contention` | Application locking design | "Kill the session and move on" |
| `enq: TM - contention` | Usually a missing foreign-key index | "Lock escalation" |
| `SQL*Net message from client` | **Idle** | A bottleneck |

## Ratios are not evidence; time is evidence

Never base a recommendation on `Buffer Hit %`, `Library Hit %`, `Soft Parse %`,
`Latch Hit %`, `Execute to Parse %`, `In-memory Sort %` or `Redo NoWait %`.
They may be cited as *corroboration* for a finding already established from DB
Time. `assert_no_ratio_recommendation()` enforces this in the toolchain and the
test suite proves it.

## Advisories and parameters

Read the advisory **curve**, not the current row. A flat curve means more
memory will not help — fix the SQL that creates the demand. Any
`init.ora`/`ALTER SYSTEM` change derived from an advisory is **HIGH risk,
human approval required**, never applied automatically, and never an
underscore parameter.

## Output contract

Produce exactly this structure (the toolchain already emits it):

```text
Instance / DB / Version / RAC / Edition
Snapshot range + Elapsed + DB Time + AAS vs CPU cores
Window Validity: VALID | QUESTIONABLE | INVALID (+reason)
Licensing note
Workload profile: CPU-bound vs wait-bound
Top bottlenecks ranked by % DB Time
Top SQL: total AND per execution, with repo location
Code-correlated findings: Finding | File:Line | Root cause | Recommendation | Risk | Confidence | Validation
Schema / index / statistics findings
Instance / parameter findings (HIGH risk — approval required)
Unmatched SQL
Not Determinable From This AWR      <-- mandatory
Required next evidence
```

Every finding carries **Evidence → Impact → Risk → Confidence → Validation**.
Findings without AWR/ASH/plan evidence are labelled `Requires runtime validation.`

## Licensing

AWR/ASH/ADDM/`DBA_HIST_*`/SQL Monitor require the **Diagnostics Pack**; SQL
Tuning Advisor and SQL Profiles require the **Tuning Pack** (Enterprise
Edition). State this every time. Offer **Statspack** where unlicensed.
Never send an unredacted production report to an external model — run the
toolchain, which redacts and logs what it removed.

## Related assets

- Tooling: `tools/oracle_diag/` (`analyze`, `compare`, `ash`, `sqlid`, `index`)
- Prompt: `.github/prompts/awr-analysis.prompt.md`
- Skills: `oracle-ash-analysis`, `oracle-awr-period-comparison`,
  `oracle-sql-plan-management`, `plsql-query-tuning`, `plsql-bulk-processing`
- Standards: `AGENTS.md` → Evidence & Diagnostics Doctrine
