"""Runtime profiling artefacts — SQL Monitor and DBMS_HPROF.

Two more places where analysis was previously model-side. Both answer a
question AWR cannot:

* **SQL Monitor** (`DBMS_SQL_MONITOR.REPORT_SQL_MONITOR`) — for one long-running
  or parallel execution, where did the time actually go, plan line by plan line,
  with actual row counts. AWR gives you totals across executions; this gives you
  one execution in full.
* **DBMS_HPROF** — where PL/SQL time went, by subprogram. When Time Model says
  "PL/SQL execution elapsed time is 32% of DB Time", this is what turns that
  percentage into a procedure name.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from .numbers import clean_text, to_float
from .xplan_parser import PlanLine, _a_time  # shared A-Time parsing


# ===========================================================================
# SQL Monitor
# ===========================================================================

@dataclass
class SqlMonitorReport:
    sql_id: str = ""
    plan_hash_value: str = ""
    status: str = ""
    duration_seconds: Optional[float] = None
    db_time_seconds: Optional[float] = None
    executions: Optional[float] = None
    dop: Optional[float] = None
    buffer_gets: Optional[float] = None
    reads_bytes: Optional[float] = None
    plan_lines: List[PlanLine] = field(default_factory=list)
    source_path: str = ""
    notes: List[str] = field(default_factory=list)


class NotASqlMonitorReport(ValueError):
    pass


_GLOBAL_FIELDS = {
    "status": r"Status\s*[:|]\s*([A-Z ]+)",
    "sql_id": r"SQL ID\s*[:|]\s*([0-9a-z]{13})",
    "plan_hash": r"SQL Execution ID|Plan Hash Value\s*[:|]\s*(\d+)",
    "duration": r"Duration\s*[:|]\s*([\d.]+)\s*s",
    "dop": r"(?:Parallel\s*)?DOP\s*[:|]\s*(\d+)",
    "db_time": r"(?:DB )?Time\s*[:|]\s*([\d.]+)\s*s",
    "buffer_gets": r"Buffer Gets\s*[:|]\s*([\d,.]+[KMG]?)",
}


def parse_sql_monitor(path: str | Path) -> SqlMonitorReport:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    report = parse_sql_monitor_string(text)
    report.source_path = str(path)
    return report


def parse_sql_monitor_string(text: str) -> SqlMonitorReport:
    if not re.search(r"SQL Monitoring Report|Global Information", text, re.IGNORECASE):
        raise NotASqlMonitorReport("No SQL Monitoring Report marker found.")

    report = SqlMonitorReport()
    for key, pattern in _GLOBAL_FIELDS.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if not match or not match.lastindex:
            continue
        value = match.group(1)
        if key == "sql_id":
            report.sql_id = value
        elif key == "plan_hash":
            report.plan_hash_value = value
        elif key == "status":
            report.status = clean_text(value)
        elif key == "duration":
            report.duration_seconds = to_float(value)
        elif key == "db_time":
            report.db_time_seconds = to_float(value)
        elif key == "dop":
            report.dop = to_float(value)
        elif key == "buffer_gets":
            report.buffer_gets = to_float(value)

    report.plan_lines = _monitor_plan_lines(text)
    if report.dop and report.dop > 1:
        report.notes.append(
            f"Executed with DOP {report.dop:.0f}. Per-line times are aggregated across "
            "parallel servers, so a slow line may be skew rather than cost — check the "
            "Parallel section for uneven work distribution."
        )
    if not report.plan_lines:
        report.notes.append("No plan-line detail parsed; only global statistics are available.")
    return report


def _monitor_plan_lines(text: str) -> List[PlanLine]:
    """The monitor's plan table: Id | Operation | Name | Rows(Estim) | Rows(Actual) ..."""
    lines: List[PlanLine] = []
    header: Optional[List[str]] = None
    for raw in text.splitlines():
        if "|" not in raw:
            continue
        cells = [clean_text(c) for c in raw.strip().strip("|").split("|")]
        joined = " ".join(cells).lower()
        if header is None:
            if "id" in [c.lower() for c in cells] and "operation" in joined:
                header = [c.lower() for c in cells]
            continue
        idx = {name: i for i, name in enumerate(header)}
        id_cell = cells[idx.get("id", 0)] if idx.get("id", 0) < len(cells) else ""
        digits = id_cell.replace("*", "").strip()
        if not digits.isdigit():
            continue

        def cell(*names: str) -> str:
            for name in names:
                for header_name, i in idx.items():
                    if name in header_name and i < len(cells):
                        return cells[i]
            return ""

        operation_raw = cells[idx.get("operation", 1)] if idx.get("operation", 1) < len(cells) else ""
        lines.append(
            PlanLine(
                id=int(digits),
                depth=len(operation_raw) - len(operation_raw.lstrip()),
                operation=clean_text(operation_raw),
                name=cell("name"),
                e_rows=to_float(cell("estim", "e-rows")),
                a_rows=to_float(cell("actual", "a-rows")),
                a_time_seconds=_a_time(cell("time")) or to_float(cell("activity")),
                buffers=to_float(cell("buffer", "gets")),
                reads=to_float(cell("read")),
                raw=raw.rstrip(),
            )
        )
    return lines


def summarize_sql_monitor(report: SqlMonitorReport) -> str:
    out: List[str] = ["# SQL Monitor Report", ""]
    out.append(f"- SQL_ID: `{report.sql_id or 'not present'}`")
    out.append(f"- Status: {report.status or 'not present'}")
    if report.duration_seconds is not None:
        out.append(f"- Duration: {report.duration_seconds:,.2f} s")
    if report.db_time_seconds is not None:
        out.append(f"- DB Time: {report.db_time_seconds:,.2f} s")
    if report.dop is not None:
        out.append(f"- DOP: {report.dop:,.0f}")
    if report.buffer_gets is not None:
        out.append(f"- Buffer gets: {report.buffer_gets:,.0f}")
    out.append("")

    if report.plan_lines:
        out.append("## Plan lines (single execution)")
        out.append("")
        out.append("| Id | Operation | Name | Est. rows | Actual rows | Misestimate |")
        out.append("|---:|---|---|---:|---:|---:|")
        for line in report.plan_lines:
            factor = ""
            if line.e_rows and line.a_rows:
                ratio = max(line.e_rows, line.a_rows) / max(min(line.e_rows, line.a_rows), 1)
                factor = f"{ratio:,.0f}x" if ratio >= 10 else ""
            out.append(
                f"| {line.id} | {line.operation} | {line.name} | "
                f"{'' if line.e_rows is None else format(line.e_rows, ',.0f')} | "
                f"{'' if line.a_rows is None else format(line.a_rows, ',.0f')} | {factor} |"
            )
        out.append("")
    for note in report.notes:
        out.append(f"> {note}")
    out.append("")
    out.append("*One execution is one sample. Confirm it is representative before "
               "generalising from it.*")
    return "\n".join(out)


# ===========================================================================
# DBMS_HPROF
# ===========================================================================

@dataclass
class HprofEntry:
    subprogram: str
    calls: Optional[float] = None
    subtree_seconds: Optional[float] = None
    function_seconds: Optional[float] = None
    owner: str = ""
    module: str = ""


@dataclass
class HprofReport:
    entries: List[HprofEntry] = field(default_factory=list)
    source_path: str = ""
    total_seconds: Optional[float] = None

    @property
    def by_self_time(self) -> List[HprofEntry]:
        return sorted(self.entries, key=lambda e: -(e.function_seconds or 0))


class NotAnHprofReport(ValueError):
    pass


#: plshprof HTML/text output: "Function Elapsed Time (microsecs) Data sorted..."
_HPROF_ROW_RE = re.compile(
    r"^\s*([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+(\S+?)\.(\S+?)(?:\.(\S+))?\s*$"
)


def parse_hprof(path: str | Path) -> HprofReport:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    report = parse_hprof_string(text)
    report.source_path = str(path)
    return report


def parse_hprof_string(text: str) -> HprofReport:
    if not re.search(r"hprof|Function Elapsed Time|Subtree Elapsed", text, re.IGNORECASE):
        raise NotAnHprofReport("No DBMS_HPROF / plshprof markers found.")

    report = HprofReport()
    # Tabular text form: subtree, function, calls, owner.module.subprogram
    for raw in text.splitlines():
        match = _HPROF_ROW_RE.match(raw)
        if not match:
            continue
        subtree, function, calls, owner, module, subprogram = match.groups()
        report.entries.append(
            HprofEntry(
                subprogram=".".join(p for p in (owner, module, subprogram) if p),
                calls=to_float(calls),
                # plshprof reports microseconds.
                subtree_seconds=(to_float(subtree) or 0) / 1_000_000,
                function_seconds=(to_float(function) or 0) / 1_000_000,
                owner=owner,
                module=module,
            )
        )
    if report.entries:
        report.total_seconds = max((e.subtree_seconds or 0) for e in report.entries)
    return report


def summarize_hprof(report: HprofReport, limit: int = 15) -> str:
    out: List[str] = ["# PL/SQL Hierarchical Profile (DBMS_HPROF)", ""]
    out.append(f"- Source: `{report.source_path}`")
    if report.total_seconds:
        out.append(f"- Longest subtree: {report.total_seconds:,.3f} s")
    out.append("")
    if not report.entries:
        out.append("No profiler rows parsed.")
        return "\n".join(out)

    out.append("## Subprograms by self (function) time")
    out.append("")
    out.append("| Subprogram | Calls | Self (s) | Subtree (s) | Self per call (ms) |")
    out.append("|---|---:|---:|---:|---:|")
    for entry in report.by_self_time[:limit]:
        per_call = (
            (entry.function_seconds or 0) / entry.calls * 1000 if entry.calls else None
        )
        out.append(
            f"| {entry.subprogram} | {'' if entry.calls is None else format(entry.calls, ',.0f')} | "
            f"{entry.function_seconds:,.3f} | {entry.subtree_seconds:,.3f} | "
            f"{'' if per_call is None else format(per_call, ',.3f')} |"
        )
    out.append("")
    out.append(
        "> **Self time** is where the CPU actually went; **subtree** includes callees. "
        "A subprogram with high subtree and low self time is a router, not a hot spot — "
        "optimise its callees. High calls with low self-per-call is a call-frequency "
        "problem: fix the caller, exactly as with an execution-count SQL problem."
    )
    return "\n".join(out)
