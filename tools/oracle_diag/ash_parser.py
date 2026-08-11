"""ASH report analysis — Sections 6.17 and 17.11.

AWR averages; ASH resolves. This module extracts the sections of an ASH report
(`ashrpt.sql`) that answer the questions AWR cannot:

* Which minutes inside the window were actually busy (spike isolation).
* Who blocked whom (blocking chains and the ultimate blocker).
* Which plan line of which SQL burned the time.
* How activity attributes by module/action/service/program.

ASH is *sampled* (1 s in memory, 10 s persisted in
`DBA_HIST_ACTIVE_SESS_HISTORY`), so every quantity derived here carries that
caveat explicitly — a 10 s sample cannot prove a 3 s event happened.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .html_tables import HtmlTable, extract_tables, find_tables
from .numbers import clean_text, to_float
from . import waits

SAMPLING_CAVEAT = (
    "ASH is a sample (1 s in V$ACTIVE_SESSION_HISTORY, 10 s in DBA_HIST_ACTIVE_SESS_HISTORY). "
    "Percentages are estimates of active-session time, not exact measurements, and short events "
    "may be missed entirely."
)


@dataclass
class AshRow:
    label: str
    pct_activity: Optional[float] = None
    detail: Dict[str, str] = field(default_factory=dict)


@dataclass
class BlockingChain:
    blocker: str
    blocked_sessions: Optional[float] = None
    pct_activity: Optional[float] = None
    event: str = ""
    sql_id: str = ""


@dataclass
class AshReport:
    source_path: str = ""
    db_name: str = ""
    instance: str = ""
    begin_time: str = ""
    end_time: str = ""
    elapsed_minutes: Optional[float] = None
    sample_count: Optional[float] = None

    top_events: List[AshRow] = field(default_factory=list)
    top_sql: List[AshRow] = field(default_factory=list)
    top_sessions: List[AshRow] = field(default_factory=list)
    top_modules: List[AshRow] = field(default_factory=list)
    top_objects: List[AshRow] = field(default_factory=list)
    top_plan_lines: List[AshRow] = field(default_factory=list)
    blocking: List[BlockingChain] = field(default_factory=list)
    activity_over_time: List[AshRow] = field(default_factory=list)
    sections_found: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


def parse_ash(path: str | Path) -> AshReport:
    file_path = Path(path)
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    report = parse_ash_string(raw)
    report.source_path = str(file_path)
    return report


def parse_ash_string(raw: str) -> AshReport:
    report = AshReport()
    tables = extract_tables(raw)

    _header(report, tables)
    report.top_events = _rows(report, tables, "Top User Events", "top user events", "top events")
    report.top_sql = _rows(report, tables, "Top SQL with Top Events", "top sql with top events", "top sql")
    report.top_sessions = _rows(report, tables, "Top Sessions", "top sessions")
    report.top_modules = _rows(report, tables, "Top Service/Module", "top service/module", "top module")
    report.top_objects = _rows(report, tables, "Top DB Objects", "top db objects")
    report.top_plan_lines = _rows(report, tables, "Top SQL with Top Row Sources", "top row sources")
    report.activity_over_time = _rows(report, tables, "Activity Over Time", "activity over time")
    report.blocking = _blocking(report, tables)

    report.notes.append(SAMPLING_CAVEAT)
    _spike_note(report)
    return report


def _header(report: AshReport, tables: List[HtmlTable]) -> None:
    # The analysis-period table is identified by its *rows* (Analysis Begin /
    # End Time), because its summary text differs across versions.
    for table in tables:
        labels = " ".join(row[0].lower() for row in table.rows if row)
        if "analysis begin" not in labels and "begin time" not in labels:
            continue
        for row in table.rows:
            if len(row) < 2:
                continue
            label = row[0].lower()
            value = clean_text(row[1])
            if "begin" in label and not report.begin_time:
                report.begin_time = value
            elif "end" in label and not report.end_time:
                report.end_time = value
            elif "elapsed" in label:
                report.elapsed_minutes = to_float(value)
            elif "sample count" in label:
                report.sample_count = to_float(value)
        break
    for table in find_tables(tables, "db name db id"):
        for row in table.rows:
            if row:
                report.db_name = clean_text(row[0])
                if len(row) > 2:
                    report.instance = clean_text(row[2])
        break


def _rows(report: AshReport, tables: List[HtmlTable], section: str, *keywords: str) -> List[AshRow]:
    for table in find_tables(tables, *keywords):
        rows: List[AshRow] = []
        for row in table.rows:
            if not row:
                continue
            label = clean_text(row[0])
            if not label:
                continue
            pct = to_float(
                table.cell(row, "% activity") or table.cell(row, "%activity") or table.cell(row, "% event")
            )
            detail = {
                header: row[i]
                for i, header in enumerate(table.headers)
                if i < len(row) and row[i]
            }
            rows.append(AshRow(label=label, pct_activity=pct, detail=detail))
        if rows:
            report.sections_found.append(section)
            return rows
    return []


def _blocking(report: AshReport, tables: List[HtmlTable]) -> List[BlockingChain]:
    chains: List[BlockingChain] = []
    for table in find_tables(tables, "top blocking sessions", "blocking session"):
        for row in table.rows:
            if not row:
                continue
            chains.append(
                BlockingChain(
                    blocker=clean_text(row[0]),
                    blocked_sessions=to_float(table.cell(row, "blocked sessions") or table.cell(row, "# blocked")),
                    pct_activity=to_float(table.cell(row, "% activity")),
                    event=clean_text(table.cell(row, "event")),
                    sql_id=clean_text(table.cell(row, "sql id")),
                )
            )
        if chains:
            report.sections_found.append("Top Blocking Sessions")
            break
    return chains


def _spike_note(report: AshReport) -> None:
    """Flag a concentrated spike: the thing AWR would have averaged away."""
    buckets = [r for r in report.activity_over_time if r.pct_activity is not None]
    if len(buckets) < 3:
        return
    peak = max(buckets, key=lambda r: r.pct_activity or 0)
    average = sum(r.pct_activity or 0 for r in buckets) / len(buckets)
    if average and (peak.pct_activity or 0) >= 2.5 * average:
        report.notes.append(
            f"Activity is concentrated: the '{peak.label}' bucket carries {peak.pct_activity:.1f}% of "
            f"sampled activity against a {average:.1f}% average. An AWR window covering this period "
            "would average the spike away — analyse the spike bucket specifically."
        )


def summarize(report: AshReport) -> str:
    """Markdown summary suitable as an LLM context pack."""
    out: List[str] = ["# ASH Analysis", ""]
    out.append(f"- Source: `{report.source_path}`")
    out.append(f"- Period: {report.begin_time or '?'} -> {report.end_time or '?'}")
    if report.sample_count is not None:
        out.append(f"- Sample count: {report.sample_count:,.0f}")
    out.append("")

    if report.top_events:
        out.append("## Top events (non-idle)")
        out.append("")
        out.append("| Event | % Activity | Interpretation |")
        out.append("|---|---:|---|")
        for row in report.top_events:
            if waits.is_idle(row.label):
                continue
            pct = "n/a" if row.pct_activity is None else f"{row.pct_activity:.1f}"
            out.append(f"| {row.label} | {pct} | {waits.interpret(row.label)} |")
        out.append("")

    if report.blocking:
        out.append("## Blocking chains")
        out.append("")
        out.append("| Blocker | Blocked sessions | % Activity | Event | SQL_ID |")
        out.append("|---|---:|---:|---|---|")
        for chain in report.blocking:
            out.append(
                f"| {chain.blocker} | {chain.blocked_sessions or '-'} | "
                f"{'' if chain.pct_activity is None else format(chain.pct_activity, '.1f')} | "
                f"{chain.event or '-'} | `{chain.sql_id or '-'}` |"
            )
        out.append("")
        out.append(
            "> A blocking chain is a **concurrency** problem, not an execution-efficiency problem. "
            "Tuning the blocked statement will not help; the transaction design of the blocker will."
        )
        out.append("")

    if report.top_plan_lines:
        out.append("## Expensive plan lines (row sources)")
        out.append("")
        for row in report.top_plan_lines[:10]:
            detail = "; ".join(f"{k}={v}" for k, v in list(row.detail.items())[:5])
            out.append(f"- {row.label} — {detail}")
        out.append("")

    out.append("## Caveats")
    out.append("")
    for note in report.notes:
        out.append(f"- {note}")
    return "\n".join(out)
