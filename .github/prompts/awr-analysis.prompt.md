---
mode: agent
description: "Analyse an AWR report into evidence-backed findings ranked by % of DB Time, correlated to repository code, with a mandatory 'not determinable' section."
---

# Prompt: AWR Analysis (evidence-first)

**Goal:** Convert a raw AWR report into ranked, code-correlated, evidence-backed
findings — or refuse, if the window cannot support conclusions.

**Instructions for Copilot:**
Act as an Enterprise Oracle Performance Engineer. Work only from numbers that
were **parsed** from the supplied report. Never recall an AWR metric, `SQL_ID`,
wait event or DB Time percentage from memory. If a value is not in the report,
say `Not present in the supplied AWR report.`

Do not paste the AWR file into the conversation — it is 1–20 MB, and reading it
into context is lossy and invites invented numbers. Run the deterministic
parser instead:

```bash
python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo . --format md \
    --problem-window '2026-08-10 09:00..2026-08-10 10:00'
```

Then reason over its output.

**Analysis Checklist:**

1. **Validity gate first.** Instance restart between snapshots, a window longer
   than the incident, an idle window (AAS ≈ 0), a period that does not overlap
   the complaint, or a single-instance report for a RAC-wide problem →
   the only correct answer is:
   > "AWR window is not representative. Requires a targeted snapshot/ASH window."
   Do not produce recommendations for such a report.
2. **DB Time is the currency.** `DB Time = DB CPU + non-idle foreground waits`.
   Compute `AAS = DB Time / Elapsed` and compare it to CPU cores.
3. **Split with Time Model** — `sql execute elapsed time`,
   `PL/SQL execution elapsed time`, `parse time elapsed`,
   `hard parse elapsed time`, `connection management call elapsed time`.
   State **CPU-bound or wait-bound** explicitly.
4. **Rank by % of DB Time**, never by raw counters and never by the order of the
   Top-10 list. Exclude idle events (`SQL*Net message from client`) entirely.
   Anything under ~5% of DB Time is reported, not recommended on.
5. **Normalise per execution.** Distinguish an execution-count problem
   (millions of cheap calls → fix the caller) from a per-execution problem
   (few expensive calls → fix the plan). They need opposite fixes.
6. **Correlate `SQL_ID` to code** — package/procedure and `file:line`. Report
   unmatched SQL rather than omitting it. Exclude Oracle recursive/internal SQL
   (`OBJ$`, `WRH$_`, `/* SQL Analyze */`) from application recommendations.
7. **Interpret waits correctly.** `db file sequential read` ≠ "indexes are
   good"; `db file scattered read` ≠ "add an index"; `log file sync` is usually
   commit *frequency* — check `log file parallel write` before blaming storage.
8. **Reject ratio-based tuning.** `Buffer Hit %`, `Library Hit %`,
   `Soft Parse %`, `Latch Hit %` are corroborating hints only, never the reason
   for a change.
9. **Advisories: read the curve.** A flat curve means more memory will not
   help. Any parameter change is HIGH risk and requires human approval.

**Output Requirements:**

1. **Report context** — DB/instance/version/RAC/edition, snapshot range,
   elapsed, DB Time, AAS vs cores, **Window Validity**, licensing note.
2. **Workload profile** — CPU-bound vs wait-bound, with the Time Model split.
3. **Top bottlenecks** ranked by % of DB Time, each citing its AWR section.
4. **Top SQL** — total *and* per execution, with repository location.
5. **Code-correlated findings** — Finding | File:Line | Root cause |
   Recommendation | Expected impact | Risk | Confidence | Validation.
6. **Parameter/instance findings** — marked HIGH risk, approval required.
7. **Unmatched SQL.**
8. **Not Determinable From This AWR** — mandatory; never omit it.
9. **Required next evidence** — ASH window, runtime plan, SQL Monitor, or a
   second AWR window for comparison.

**Licensing:** AWR/ASH/ADDM/`DBA_HIST_*`/SQL Monitor require the Diagnostics
Pack; SQL Tuning Advisor and SQL Profiles require the Tuning Pack (Enterprise
Edition). State this. Offer Statspack where unlicensed. Never send an
unredacted production report to an external model.

**User Input Needed:**

* **AWR report:** [path to the `.html`/`.txt` file in the repo — do not paste its contents]
* **Problem window:** [when did users actually experience the problem?]
* **Repository root:** [for `SQL_ID` → code correlation, usually `.`]
* **Target version / RAC:** [e.g. 19c, single instance]

**Example Prompt to Copilot:**
> "Analyse `diagnostics/awrrpt_1_48120_48121.html`. Users reported timeouts between
> 09:10 and 09:40 on 10-Aug. Correlate the top SQL to our packages and tell me what
> the AWR cannot answer."
