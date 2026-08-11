"""AWR period comparison and regression detection — Section 17.13.

Answers the only question that matters when someone says "it got slower":

    Did the database get slower, or did the workload get bigger?

The separation is made by normalising per execution *before* declaring a
regression. A statement whose total elapsed time doubled while its executions
doubled has not regressed — its callers changed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .model import AwrReport, Finding, TopSqlRow
from .numbers import pct_of, safe_div

#: Minimum per-execution degradation before a statement counts as regressed.
REGRESSION_PCT = 25.0
#: Minimum total DB Time share (in either window) worth reporting.
MIN_SHARE_PCT = 2.0


@dataclass
class SqlDelta:
    sql_id: str
    baseline: Optional[TopSqlRow]
    current: Optional[TopSqlRow]
    elapsed_per_exec_delta_pct: Optional[float] = None
    executions_delta_pct: Optional[float] = None
    gets_per_exec_delta_pct: Optional[float] = None
    plan_changed: bool = False
    verdict: str = "UNCHANGED"      # REGRESSED | IMPROVED | WORKLOAD-GROWTH | NEW | GONE | UNCHANGED
    explanation: str = ""


@dataclass
class ComparisonResult:
    baseline: AwrReport
    current: AwrReport
    db_time_delta_pct: Optional[float]
    aas_baseline: Optional[float]
    aas_current: Optional[float]
    workload_delta_pct: Optional[float]
    sql_deltas: List[SqlDelta] = field(default_factory=list)
    wait_deltas: List[Dict[str, object]] = field(default_factory=list)
    parameter_diffs: Dict[str, str] = field(default_factory=dict)
    headline: str = ""

    @property
    def regressions(self) -> List[SqlDelta]:
        return [d for d in self.sql_deltas if d.verdict == "REGRESSED"]


def compare(baseline: AwrReport, current: AwrReport) -> ComparisonResult:
    result = ComparisonResult(
        baseline=baseline,
        current=current,
        db_time_delta_pct=_delta_pct(baseline.db_time_seconds, current.db_time_seconds),
        aas_baseline=baseline.average_active_sessions,
        aas_current=current.average_active_sessions,
        workload_delta_pct=_workload_delta(baseline, current),
    )
    result.sql_deltas = _sql_deltas(baseline, current)
    result.wait_deltas = _wait_deltas(baseline, current)
    result.parameter_diffs = _parameter_diffs(baseline, current)
    result.headline = _headline(result)
    return result


def _delta_pct(before: Optional[float], after: Optional[float]) -> Optional[float]:
    if before in (None, 0) or after is None:
        return None
    return (after - before) / before * 100.0


def _workload_delta(baseline: AwrReport, current: AwrReport) -> Optional[float]:
    """Workload volume change, measured per second so window lengths differ safely."""
    for key in ("executes (sql):", "executes (sql)", "user calls:", "transactions:"):
        before = baseline.load_profile.get(key)
        after = current.load_profile.get(key)
        if before and after and before.value and after.value is not None:
            return _delta_pct(before.value, after.value)
    return None


def _sql_deltas(baseline: AwrReport, current: AwrReport) -> List[SqlDelta]:
    sql_ids = set(baseline.top_sql) | set(current.top_sql)
    deltas: List[SqlDelta] = []
    for sql_id in sql_ids:
        before = baseline.top_sql.get(sql_id)
        after = current.top_sql.get(sql_id)
        delta = SqlDelta(sql_id=sql_id, baseline=before, current=after)

        if before is None:
            delta.verdict = "NEW"
            delta.explanation = "Statement appears in the current window only."
            deltas.append(delta)
            continue
        if after is None:
            delta.verdict = "GONE"
            delta.explanation = "Statement was in the baseline top SQL but not in the current window."
            deltas.append(delta)
            continue

        delta.elapsed_per_exec_delta_pct = _delta_pct(before.elapsed_per_exec, after.elapsed_per_exec)
        delta.executions_delta_pct = _delta_pct(before.executions, after.executions)
        delta.gets_per_exec_delta_pct = _delta_pct(before.gets_per_exec, after.gets_per_exec)
        delta.plan_changed = bool(
            before.plan_hash_value and after.plan_hash_value
            and before.plan_hash_value != after.plan_hash_value
        )

        per_exec = delta.elapsed_per_exec_delta_pct
        execs = delta.executions_delta_pct
        if per_exec is not None and per_exec >= REGRESSION_PCT:
            delta.verdict = "REGRESSED"
            delta.explanation = (
                f"Elapsed per execution rose {per_exec:.0f}% "
                f"({before.elapsed_per_exec:.4f}s -> {after.elapsed_per_exec:.4f}s)"
            )
            if delta.plan_changed:
                delta.explanation += (
                    f"; PLAN_HASH_VALUE changed {before.plan_hash_value} -> {after.plan_hash_value} "
                    "(plan regression candidate for SQL Plan Management)."
                )
            elif delta.gets_per_exec_delta_pct and delta.gets_per_exec_delta_pct >= REGRESSION_PCT:
                delta.explanation += (
                    f"; buffer gets per execution rose {delta.gets_per_exec_delta_pct:.0f}% — "
                    "the statement is doing more work per call (data volume or plan quality)."
                )
            else:
                delta.explanation += (
                    "; buffer gets per execution are stable, so look outside the plan "
                    "(contention, I/O latency, or concurrency) — confirm with ASH."
                )
        elif per_exec is not None and per_exec <= -REGRESSION_PCT:
            delta.verdict = "IMPROVED"
            delta.explanation = f"Elapsed per execution fell {abs(per_exec):.0f}%."
        elif execs is not None and execs >= REGRESSION_PCT:
            delta.verdict = "WORKLOAD-GROWTH"
            delta.explanation = (
                f"Executions rose {execs:.0f}% while elapsed per execution was stable "
                f"({per_exec:.0f}%)." if per_exec is not None else
                f"Executions rose {execs:.0f}% with stable per-execution cost."
            )
            delta.explanation += " The database did not get slower — it was asked to do more."
        deltas.append(delta)

    deltas.sort(key=lambda d: -(abs(d.elapsed_per_exec_delta_pct or 0)))
    return deltas


def _wait_deltas(baseline: AwrReport, current: AwrReport) -> List[Dict[str, object]]:
    from . import waits

    before_map = {e.event: e for e in baseline.foreground_events}
    rows: List[Dict[str, object]] = []
    for event in current.foreground_events:
        if waits.is_idle(event.event, event.wait_class):
            continue
        before = before_map.get(event.event)
        rows.append(
            {
                "event": event.event,
                "baseline_pct_db_time": before.pct_db_time if before else None,
                "current_pct_db_time": event.pct_db_time,
                "delta_pct_points": (
                    None if before is None or before.pct_db_time is None or event.pct_db_time is None
                    else round(event.pct_db_time - before.pct_db_time, 2)
                ),
            }
        )
    rows.sort(key=lambda r: -(abs(r["delta_pct_points"] or 0)))
    return rows


def _parameter_diffs(baseline: AwrReport, current: AwrReport) -> Dict[str, str]:
    diffs: Dict[str, str] = {}
    for name, value in current.parameters.items():
        old = baseline.parameters.get(name)
        if old is not None and old != value:
            diffs[name] = f"{old} -> {value}"
    return diffs


def _headline(result: ComparisonResult) -> str:
    db_time = result.db_time_delta_pct
    workload = result.workload_delta_pct
    if db_time is None:
        return "DB Time not present in one of the reports — comparison is incomplete."
    if workload is None:
        return (
            f"DB Time changed {db_time:+.0f}%. Workload volume could not be measured, so "
            "'slower' vs 'busier' is not determinable from these reports."
        )
    if db_time > 15 and workload > 15 and db_time <= workload * 1.3:
        return (
            f"Workload grew {workload:+.0f}% and DB Time grew {db_time:+.0f}% — this is "
            "workload growth, not a performance regression."
        )
    if db_time > 15 and workload < 5:
        return (
            f"DB Time grew {db_time:+.0f}% while workload volume changed only {workload:+.0f}% — "
            "a genuine performance regression. Inspect the per-execution deltas below."
        )
    if db_time < -15:
        return f"DB Time fell {abs(db_time):.0f}% — the current window is faster than the baseline."
    return f"DB Time changed {db_time:+.0f}% against a workload change of {workload:+.0f}%."


def comparison_findings(result: ComparisonResult) -> List[Finding]:
    """Regression findings, feeding SQL Plan Management remediation (Section 17.14)."""
    findings: List[Finding] = []
    for delta in result.regressions[:10]:
        after = delta.current
        share = after.pct_db_time if after else None
        if share is not None and share < MIN_SHARE_PCT:
            continue
        recommendation = (
            "Capture the baseline plan and pin it: load the known-good PLAN_HASH_VALUE from AWR "
            f"with DBMS_SPM.LOAD_PLANS_FROM_AWR (or from the cursor cache) for SQL_ID {delta.sql_id}, "
            "verify with DBA_SQL_PLAN_BASELINES, then fix the underlying cause (statistics, "
            "cardinality) before dropping the baseline. SQL Plan Baseline changes are HIGH risk "
            "and require DBA approval."
            if delta.plan_changed
            else
            "Per-execution cost rose without a plan change — investigate data volume growth, "
            "statistics staleness, contention and I/O latency using ASH for the same period "
            "before changing the statement."
        )
        findings.append(
            Finding(
                title=f"SQL_ID {delta.sql_id} regressed per execution",
                awr_section="DBA_HIST_SQLSTAT / AWR Compare Periods",
                metric=delta.explanation,
                pct_db_time=share,
                affected=delta.sql_id,
                root_cause=(
                    "Plan regression (PLAN_HASH_VALUE changed)."
                    if delta.plan_changed
                    else "Per-execution cost increase without a plan change."
                ),
                code_correlation=(
                    f"{after.repo_file}:{after.repo_line}" if after and after.repo_file else ""
                ),
                recommendation=recommendation,
                expected_impact="HIGH" if (share or 0) >= 10 else "MEDIUM",
                risk="HIGH" if delta.plan_changed else "MEDIUM",
                confidence="HIGH" if delta.plan_changed else "MEDIUM",
                evidence_class="OBSERVED",
                validation=(
                    "Compare elapsed per execution and PLAN_HASH_VALUE for this SQL_ID across the "
                    "next window; confirm the baseline is ACCEPTED and used."
                ),
                requires_human_approval=delta.plan_changed,
            )
        )
    return findings
