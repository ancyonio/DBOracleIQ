"""DB Time as the ranking currency — Section 17.4.

    DB Time = DB CPU + non-idle foreground wait time
    AAS     = DB Time / Elapsed Time

Everything the analyser reports is ranked by contribution to DB Time. A "top"
wait event worth 2% of DB Time is not worth a code change, and this module is
what makes that judgement numeric.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .model import AwrReport, WaitEventRow
from .numbers import pct_of
from . import waits

#: Findings below this share of DB Time are reported as informational only.
MATERIALITY_PCT = 5.0


@dataclass
class WorkloadProfile:
    db_time_seconds: Optional[float]
    elapsed_seconds: Optional[float]
    average_active_sessions: Optional[float]
    cpu_cores: Optional[float]
    db_cpu_seconds: Optional[float]
    db_cpu_pct: Optional[float]
    sql_execute_pct: Optional[float]
    plsql_pct: Optional[float]
    parse_pct: Optional[float]
    hard_parse_pct: Optional[float]
    connection_mgmt_pct: Optional[float]
    classification: str            # CPU-BOUND | WAIT-BOUND | MIXED | UNKNOWN
    cpu_saturation: str            # SATURATED | HEADROOM | UNKNOWN
    notes: List[str]


def _time_model_pct(report: AwrReport, *names: str) -> Optional[float]:
    """% of DB Time for a Time Model statistic, parsed or derived."""
    db_time = report.db_time_seconds
    for name in names:
        pct_metric = report.time_model.get(name.lower() + " %")
        if pct_metric and pct_metric.value is not None:
            return pct_metric.value
        metric = report.time_model.get(name.lower())
        if metric and metric.value is not None and db_time:
            return pct_of(metric.value, db_time)
    return None


def _time_model_seconds(report: AwrReport, *names: str) -> Optional[float]:
    for name in names:
        metric = report.time_model.get(name.lower())
        if metric and metric.value is not None:
            return metric.value
    return None


def profile_workload(report: AwrReport) -> WorkloadProfile:
    """Split the problem before touching any code (Section 17.4)."""
    db_time = report.db_time_seconds
    elapsed = (report.snapshot.elapsed_minutes or 0) * 60.0 or None
    aas = report.average_active_sessions
    cores = report.instance.cores or report.instance.cpus

    db_cpu_seconds = _time_model_seconds(report, "DB CPU")
    if db_cpu_seconds is None:
        cpu_metric = report.load_profile.get("db cpu(s):") or report.load_profile.get("db cpu(s)")
        if cpu_metric and cpu_metric.value is not None and elapsed:
            db_cpu_seconds = cpu_metric.value * elapsed
    db_cpu_pct = _time_model_pct(report, "DB CPU")
    if db_cpu_pct is None and db_cpu_seconds is not None and db_time:
        db_cpu_pct = pct_of(db_cpu_seconds, db_time)

    profile = WorkloadProfile(
        db_time_seconds=db_time,
        elapsed_seconds=elapsed,
        average_active_sessions=aas,
        cpu_cores=cores,
        db_cpu_seconds=db_cpu_seconds,
        db_cpu_pct=db_cpu_pct,
        sql_execute_pct=_time_model_pct(report, "sql execute elapsed time"),
        plsql_pct=_time_model_pct(report, "PL/SQL execution elapsed time"),
        parse_pct=_time_model_pct(report, "parse time elapsed"),
        hard_parse_pct=_time_model_pct(report, "hard parse elapsed time"),
        connection_mgmt_pct=_time_model_pct(report, "connection management call elapsed time"),
        classification="UNKNOWN",
        cpu_saturation="UNKNOWN",
        notes=[],
    )

    # --- CPU-bound vs wait-bound ------------------------------------------
    if db_cpu_pct is None:
        profile.notes.append(
            "DB CPU not present in the supplied report — CPU-bound vs wait-bound "
            "classification is not determinable."
        )
    elif db_cpu_pct >= 65:
        profile.classification = "CPU-BOUND"
        profile.notes.append(
            f"DB CPU is {db_cpu_pct:.1f}% of DB Time: the workload is CPU-bound. Reduce work "
            "done (logical reads, executions, PL/SQL calls) — faster I/O will not help."
        )
    elif db_cpu_pct <= 35:
        profile.classification = "WAIT-BOUND"
        profile.notes.append(
            f"DB CPU is {db_cpu_pct:.1f}% of DB Time: the workload is wait-bound. Rank the "
            "non-idle foreground waits and trace the dominant one to code or configuration."
        )
    else:
        profile.classification = "MIXED"
        profile.notes.append(
            f"DB CPU is {db_cpu_pct:.1f}% of DB Time: neither CPU nor waits dominate; address "
            "the single largest DB Time contributor first."
        )

    # --- AAS vs cores ------------------------------------------------------
    if aas is not None and cores:
        if aas > cores:
            profile.cpu_saturation = "SATURATED"
            profile.notes.append(
                f"Average Active Sessions {aas:.2f} exceeds {cores:.0f} CPU cores — the "
                "instance was demanding more concurrency than the host can serve; queueing "
                "inflates every response time in this window."
            )
        else:
            profile.cpu_saturation = "HEADROOM"
            profile.notes.append(
                f"Average Active Sessions {aas:.2f} against {cores:.0f} CPU cores — CPU capacity "
                "was not the limit for this window."
            )
    elif aas is not None:
        profile.notes.append(
            f"Average Active Sessions {aas:.2f}; CPU core count not present in the report, so "
            "saturation cannot be assessed."
        )

    if profile.plsql_pct is not None and profile.plsql_pct >= 25:
        profile.notes.append(
            f"PL/SQL execution elapsed time is {profile.plsql_pct:.1f}% of DB Time — a "
            "significant share of the workload is procedural, so look at PL/SQL structure "
            "(context switching, row-by-row DML) and not only at SQL plans."
        )
    if profile.hard_parse_pct is not None and profile.hard_parse_pct >= 5:
        profile.notes.append(
            f"Hard parse elapsed time is {profile.hard_parse_pct:.1f}% of DB Time — parsing is "
            "material; check for literal SQL before tuning any statement."
        )
    if profile.connection_mgmt_pct is not None and profile.connection_mgmt_pct >= 5:
        profile.notes.append(
            f"Connection management call elapsed time is {profile.connection_mgmt_pct:.1f}% of "
            "DB Time — the application is connecting too often (missing connection pool)."
        )
    return profile


def rank_foreground_events(report: AwrReport, include_idle: bool = False) -> List[WaitEventRow]:
    """Non-idle foreground events ordered by % of DB Time.

    Idle events are removed, not down-weighted: treating the Top-N list as a
    to-do list is the anti-pattern this guards against.
    """
    db_time = report.db_time_seconds
    ranked: List[WaitEventRow] = []
    for event in report.foreground_events:
        if not include_idle and waits.is_idle(event.event, event.wait_class):
            continue
        if event.pct_db_time is None and event.total_wait_seconds is not None and db_time:
            event.pct_db_time = pct_of(event.total_wait_seconds, db_time)
        ranked.append(event)
    ranked.sort(key=lambda e: -(e.pct_db_time or 0.0))
    return ranked


def idle_events_excluded(report: AwrReport) -> List[str]:
    return [
        event.event
        for event in report.foreground_events
        if waits.is_idle(event.event, event.wait_class)
    ]


def is_material(pct_db_time: Optional[float], threshold: float = MATERIALITY_PCT) -> bool:
    return pct_db_time is not None and pct_db_time >= threshold


def rank_top_sql(report: AwrReport, limit: int = 15):
    """Top SQL ordered by contribution to DB Time, with per-execution context."""
    db_time = report.db_time_seconds
    rows = list(report.top_sql.values())
    for row in rows:
        if row.pct_db_time is None and row.elapsed_seconds is not None and db_time:
            row.pct_db_time = pct_of(row.elapsed_seconds, db_time)
    rows.sort(key=lambda r: -(r.pct_db_time or 0.0))
    return rows[:limit]


def classify_sql_problem(row) -> str:
    """Distinguish an execution-count problem from a per-execution problem (17.7).

    5M cheap executions and 5 expensive ones both dominate DB Time, and they
    require opposite fixes: reduce calls vs fix the plan.
    """
    if row.executions is None or row.elapsed_per_exec is None:
        return "UNDETERMINED — executions or elapsed-per-execution not present in the report."
    if row.executions >= 100_000 and row.elapsed_per_exec < 0.05:
        return (
            "EXECUTION-COUNT problem: each execution is cheap "
            f"({row.elapsed_per_exec * 1000:.1f} ms) but it ran {row.executions:,.0f} times. "
            "Fix the calling pattern (set-based rewrite, caching, fewer round trips) — "
            "tuning the statement itself will not recover the time."
        )
    if row.executions <= 1_000 and row.elapsed_per_exec >= 1.0:
        return (
            "PER-EXECUTION problem: only {:,.0f} executions at {:.2f} s each. "
            "Fix the plan/access path for this statement.".format(row.executions, row.elapsed_per_exec)
        )
    return (
        f"MIXED: {row.executions:,.0f} executions at {row.elapsed_per_exec:.3f} s each — "
        "assess both call frequency and plan efficiency."
    )
