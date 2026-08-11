"""AWR report parser (HTML and text) — Section 17.1 / 17.2.

Produces an :class:`~oracle_diag.model.AwrReport` in which every number was
*extracted from the supplied file*. Sections that could not be located are
recorded in ``sections_missing`` so the report can honestly state
"Not present in the supplied AWR report." instead of inventing a value.

Version drift is handled by keyword matching on the table label (anchor +
heading + ``summary``) and on column-header fragments, never on fixed table
indexes or exact header strings.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional

from .html_tables import HtmlTable, extract_tables, find_tables
from .model import (
    AdvisoryRow,
    AwrReport,
    InstanceInfo,
    Metric,
    SegmentRow,
    SnapshotInfo,
    TopSqlRow,
    WaitEventRow,
)
from .numbers import clean_text, minutes_from_time_cell, to_float, to_int

SQL_ID_RE = re.compile(r"\b([0-9a-z]{13})\b")

# Sections the analyser expects in a standard single-instance AWR report.
EXPECTED_SECTIONS = [
    "Database Instance Information",
    "Host Information",
    "Snapshot Information",
    "Load Profile",
    "Instance Efficiency Percentages",
    "Top Foreground Events",
    "Wait Classes",
    "Time Model Statistics",
    "SQL ordered by Elapsed Time",
    "SQL ordered by CPU Time",
    "SQL ordered by User I/O Wait Time",
    "SQL ordered by Gets",
    "SQL ordered by Reads",
    "SQL ordered by Executions",
    "SQL ordered by Parse Calls",
    "Complete List of SQL Text",
    "Instance Activity Statistics",
    "Segment Statistics",
    "Advisory Statistics",
    "init.ora Parameters",
]


class NotAnAwrReport(ValueError):
    """Raised when the supplied file is not a recognisable Oracle report."""


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

def parse_awr(path: str | Path) -> AwrReport:
    """Parse an AWR report from disk (HTML or text, auto-detected)."""
    file_path = Path(path)
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    report = parse_awr_string(raw, source_path=str(file_path))
    return report


def parse_awr_string(raw: str, source_path: str = "<memory>") -> AwrReport:
    kind, fmt = detect_report(raw)
    if kind == "unknown":
        raise NotAnAwrReport(
            f"{source_path}: not a recognisable AWR/ASH/ADDM/Statspack report "
            "(no WORKLOAD REPOSITORY / ASH / ADDM / STATSPACK marker found)."
        )
    if fmt == "html":
        report = _parse_html(raw)
    else:
        report = _parse_text(raw)
    report.source_path = source_path
    report.source_format = fmt
    report.report_kind = kind
    _finalise_sections(report)
    return report


def detect_report(raw: str) -> tuple[str, str]:
    """Return ``(kind, format)`` for a report body.

    ``kind`` is one of awr, awr-global, awr-diff, awr-sql, ash, addm,
    statspack, unknown. Detection is textual so a mislabelled ``.html``
    extension on a text report is still handled correctly.
    """
    head = raw[:20000]
    lowered = head.lower()
    fmt = "html" if ("<html" in lowered or "<table" in lowered) else "text"

    if "compare periods report" in lowered or "awrddrpt" in lowered:
        return "awr-diff", fmt
    if "workload repository rac report" in lowered or "awr global report" in lowered:
        return "awr-global", fmt
    if "sql report" in lowered and "workload repository" in lowered:
        return "awr-sql", fmt
    if "workload repository report" in lowered or "workload repository" in lowered:
        return "awr", fmt
    if "ash report" in lowered or "active session history" in lowered:
        return "ash", fmt
    if "addm report" in lowered or "adddm" in lowered or "automatic database diagnostic" in lowered:
        return "addm", fmt
    if "statspack report" in lowered or "statspack" in lowered:
        return "statspack", fmt
    return "unknown", fmt


# ---------------------------------------------------------------------------
# HTML parsing
# ---------------------------------------------------------------------------

#: AWR states a mid-window restart in prose; the deltas are invalid when it does.
_RESTART_RE = re.compile(
    r"(instance\s+was\s+shut\s*down|shutdown\s+(?:and|/)\s*startup|"
    r"restarted\s+between\s+snapshots|instance\s+restart)",
    re.IGNORECASE,
)


def _parse_html(raw: str) -> AwrReport:
    report = AwrReport()
    tables = extract_tables(raw)
    if not tables:
        report.parse_warnings.append("No HTML tables found — report may be truncated or empty.")
        return report

    _html_instance(report, tables)
    _html_snapshot(report, tables)
    _html_load_profile(report, tables)
    _html_efficiency(report, tables)
    _html_wait_events(report, tables)
    _html_time_model(report, tables)
    _html_host_cpu(report, tables)
    _html_top_sql(report, tables)
    _html_sql_text(report, tables)
    _html_instance_activity(report, tables)
    _html_segments(report, tables)
    _html_advisories(report, tables)
    _html_parameters(report, tables)
    _html_rac(report, tables)

    if any(getattr(t, "truncated", False) for t in tables):
        report.parse_warnings.append(
            "Report HTML ended inside a table — the file appears truncated."
        )
    _detect_restart(report, raw)
    return report


def _detect_restart(report: AwrReport, raw: str) -> None:
    snap = report.snapshot
    if snap.startup_time_begin and snap.startup_time_end and snap.startup_time_begin != snap.startup_time_end:
        snap.restart_detected = True
        snap.restart_evidence = f"startup time {snap.startup_time_begin} -> {snap.startup_time_end}"
        return
    match = _RESTART_RE.search(raw)
    if match:
        snap.restart_detected = True
        snap.restart_evidence = f"report states: '{match.group(0)}'"


def _seen(report: AwrReport, section: str) -> None:
    if section not in report.sections_found:
        report.sections_found.append(section)


def _kv_from_table(table: HtmlTable) -> Dict[str, List[str]]:
    """Map first-column label -> remaining cells, for AWR's label/value tables."""
    result: Dict[str, List[str]] = {}
    for row in table.rows:
        if not row:
            continue
        key = row[0].rstrip(":").strip().lower()
        if key:
            result[key] = row[1:]
    return result


def _html_instance(report: AwrReport, tables: List[HtmlTable]) -> None:
    info = InstanceInfo()

    for table in find_tables(tables, "database instance information", "db name db id"):
        idx = {h.lower(): i for i, h in enumerate(table.headers)}
        for row in table.rows:
            def col(*names: str) -> str:
                for name in names:
                    for header, i in idx.items():
                        if name in header and i < len(row):
                            return row[i]
                return ""
            info.db_name = info.db_name or col("db name")
            info.db_id = info.db_id or col("db id")
            if not info.instance_name:
                info.instance_name = col("instance")
            info.instance_number = info.instance_number or to_int(col("inst num", "instance number"))
            info.release = info.release or col("release", "version")
            rac = col("rac").strip().upper()
            if rac:
                info.rac = rac.startswith("Y")
            edition = col("edition")
            if edition:
                info.edition = edition
        _seen(report, "Database Instance Information")
        break

    for table in find_tables(tables, "host information", "host name platform"):
        idx = {h.lower(): i for i, h in enumerate(table.headers)}
        for row in table.rows:
            def col(*names: str) -> str:
                for name in names:
                    for header, i in idx.items():
                        if name in header and i < len(row):
                            return row[i]
                return ""
            info.host = info.host or col("host name")
            info.cpus = info.cpus or to_float(col("cpus"))
            info.cores = info.cores or to_float(col("cores"))
            info.sockets = info.sockets or to_float(col("sockets"))
            info.memory_gb = info.memory_gb or to_float(col("memory"))
        _seen(report, "Host Information")
        break

    # A global (RAC) report lists every instance in its header table.
    if find_tables(tables, "rac statistics", "global cache load profile"):
        info.rac = True
    report.instance = info


def _html_snapshot(report: AwrReport, tables: List[HtmlTable]) -> None:
    snap = SnapshotInfo()
    for table in find_tables(tables, "snapshot information", "begin snap"):
        kv = _kv_from_table(table)
        begin = kv.get("begin snap", [])
        end = kv.get("end snap", [])
        if begin:
            snap.begin_snap = to_int(begin[0])
            if len(begin) > 1:
                snap.begin_time = begin[1]
            if len(begin) > 2:
                snap.begin_sessions = to_float(begin[2])
        if end:
            snap.end_snap = to_int(end[0])
            if len(end) > 1:
                snap.end_time = end[1]
            if len(end) > 2:
                snap.end_sessions = to_float(end[2])
        if "elapsed" in kv:
            snap.elapsed_minutes = minutes_from_time_cell(kv["elapsed"][0])
        if "db time" in kv:
            snap.db_time_minutes = minutes_from_time_cell(kv["db time"][0])
        _seen(report, "Snapshot Information")
        break

    # Startup time appears in the instance-info table on some versions and in a
    # dedicated row on others; it is what proves an instance restart.
    for table in tables:
        idx = table.column_index("startup time")
        if idx is None:
            continue
        values = [row[idx] for row in table.rows if idx < len(row) and row[idx]]
        if len(values) >= 2:
            snap.startup_time_begin, snap.startup_time_end = values[0], values[-1]
        elif values:
            snap.startup_time_begin = snap.startup_time_end = values[0]
        break
    report.snapshot = snap


def _html_load_profile(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "load profile", "per second per transaction"):
        per_second = table.column_index("per second")
        for row in table.rows:
            if not row:
                continue
            name = row[0].strip()
            if not name:
                continue
            value = row[per_second] if per_second is not None and per_second < len(row) else (
                row[1] if len(row) > 1 else ""
            )
            report.load_profile[name.lower()] = Metric(
                name=name,
                value=to_float(value),
                unit="per second",
                section="Load Profile",
                raw=value,
            )
        _seen(report, "Load Profile")
        break


def _html_efficiency(report: AwrReport, tables: List[HtmlTable]) -> None:
    """Parse Instance Efficiency ratios but keep them quarantined (17.6).

    Two layouts exist across versions: headers-are-metric-names with a single
    value row, and label/value pairs across each row. Both are handled.
    """
    def record(name: str, raw: str) -> None:
        cleaned = name.rstrip(":").strip()
        if cleaned:
            report.efficiency_ratios[cleaned.lower()] = Metric(
                name=cleaned,
                value=to_float(raw),
                unit="%",
                section="Instance Efficiency Percentages",
                raw=raw,
            )

    for table in find_tables(tables, "instance efficiency", "buffer hit"):
        # A synthesized header means the table had no <th> at all — that is the
        # label/value-pair layout used by 11g/12c, and the promoted row is data.
        pair_rows = list(table.rows)
        if table.synthesized_header:
            pair_rows.insert(0, table.headers)
            header_layout = False
        else:
            header_layout = bool(table.headers) and any("%" in h for h in table.headers)

        if header_layout:
            for row in table.rows:
                for i, header in enumerate(table.headers):
                    if i < len(row):
                        record(header, row[i])
        else:
            for row in pair_rows:
                for i in range(0, len(row) - 1, 2):
                    record(row[i], row[i + 1])
        _seen(report, "Instance Efficiency Percentages")
        break


def _first_cell(table: HtmlTable, row: List[str], *keyword_sets: str) -> str:
    """First non-empty cell whose header matches any of the keyword sets.

    Column headers are the main axis of AWR version drift, so every lookup goes
    through here with the known wordings rather than assuming one spelling.
    """
    for keywords in keyword_sets:
        value = table.cell(row, *keywords.split("|"))
        if value:
            return value
    return ""


def _wait_rows(table: HtmlTable, section: str) -> List[WaitEventRow]:
    rows: List[WaitEventRow] = []
    for row in table.rows:
        event = table.cell(row, "event") or (row[0] if row else "")
        event = clean_text(event)
        if not event:
            continue
        # Header wording for the same quantity differs by release:
        #   19c  "Total Wait Time (sec)"   |  % DB time
        #   12c  "Time(s)"                 |  % Total Call Time
        #   11g  "Time (s)"                |  % Total Call Time
        total = _first_cell(
            table, row, "total wait time", "time(s)", "time (s)", "wait time"
        )
        rows.append(
            WaitEventRow(
                event=event,
                waits=to_float(table.cell(row, "waits")),
                total_wait_seconds=to_float(total),
                avg_wait_ms=_avg_wait_ms(_first_cell(table, row, "avg wait", "avg time")),
                pct_db_time=to_float(
                    _first_cell(
                        table, row,
                        "% db time", "%db time", "% dbtime",
                        "% total call time", "% total time",
                    )
                ),
                wait_class=clean_text(table.cell(row, "wait class")),
                section=section,
            )
        )
    return rows


def _avg_wait_ms(cell: str) -> Optional[float]:
    """AWR prints avg wait as e.g. "1.23ms", "512us", "2.1s"."""
    text = clean_text(cell).lower()
    value = to_float(text)
    if value is None:
        return None
    if "us" in text or "μs" in text:
        return value / 1000.0
    if "ns" in text:
        return value / 1_000_000.0
    if re.search(r"\d\s*s\b", text) and "ms" not in text:
        return value * 1000.0
    return value


def _html_wait_events(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "foreground events", "top 10 foreground", "top 5 timed"):
        report.foreground_events = _wait_rows(
            table, "Top 10 Foreground Events by Total Wait Time"
        )
        _seen(report, "Top Foreground Events")
        break
    for table in find_tables(tables, "background wait events"):
        report.background_events = _wait_rows(table, "Background Wait Events")
        _seen(report, "Background Wait Events")
        break
    for table in find_tables(tables, "wait classes by total wait", "wait class statistics"):
        report.wait_classes = _wait_rows(table, "Wait Classes by Total Wait Time")
        _seen(report, "Wait Classes")
        break


def _html_time_model(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "time model", "statistic name time"):
        for row in table.rows:
            name = clean_text(table.cell(row, "statistic") or (row[0] if row else ""))
            if not name:
                continue
            report.time_model[name.lower()] = Metric(
                name=name,
                value=to_float(table.cell(row, "time (s)") or (row[1] if len(row) > 1 else "")),
                unit="s",
                section="Time Model Statistics",
                raw=table.cell(row, "time (s)"),
            )
            pct = table.cell(row, "% of db time") or table.cell(row, "% db time")
            if pct:
                report.time_model[name.lower() + " %"] = Metric(
                    name=name + " % of DB Time",
                    value=to_float(pct),
                    unit="%",
                    section="Time Model Statistics",
                    raw=pct,
                )
        _seen(report, "Time Model Statistics")
        break


def _html_host_cpu(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "host cpu"):
        for row in table.rows:
            for i, header in enumerate(table.headers):
                if i < len(row):
                    report.host_cpu[header.strip().lower()] = Metric(
                        name=header.strip(),
                        value=to_float(row[i]),
                        section="Host CPU",
                        raw=row[i],
                    )
        _seen(report, "Host CPU")
        break


# -- Top SQL ---------------------------------------------------------------

_SQL_SECTIONS = [
    ("SQL ordered by Elapsed Time", "sql ordered by elapsed"),
    ("SQL ordered by CPU Time", "sql ordered by cpu"),
    ("SQL ordered by User I/O Wait Time", "sql ordered by user i/o"),
    ("SQL ordered by Gets", "sql ordered by gets"),
    ("SQL ordered by Reads", "sql ordered by reads"),
    ("SQL ordered by Executions", "sql ordered by executions"),
    ("SQL ordered by Parse Calls", "sql ordered by parse calls"),
]


def _html_top_sql(report: AwrReport, tables: List[HtmlTable]) -> None:
    for section, keywords in _SQL_SECTIONS:
        for table in find_tables(tables, keywords):
            for row in table.rows:
                sql_id = _extract_sql_id(table, row)
                if not sql_id:
                    continue
                entry = report.top_sql.setdefault(sql_id, TopSqlRow(sql_id=sql_id))
                _merge_sql_row(entry, table, row, section)
            _seen(report, section)
            break


def _extract_sql_id(table: HtmlTable, row: List[str]) -> str:
    cell = table.cell(row, "sql id")
    match = SQL_ID_RE.search(clean_text(cell))
    if match:
        return match.group(1)
    # Fall back to scanning the row: some versions wrap the id in an anchor.
    for value in row:
        match = SQL_ID_RE.search(clean_text(value))
        if match and not value.strip().isdigit():
            return match.group(1)
    return ""


def _merge_sql_row(entry: TopSqlRow, table: HtmlTable, row: List[str], section: str) -> None:
    def num(*keywords: str) -> Optional[float]:
        return to_float(table.cell(row, *keywords))

    entry.sections.append(section)
    entry.elapsed_seconds = entry.elapsed_seconds if entry.elapsed_seconds is not None else num("elapsed time")
    entry.executions = entry.executions if entry.executions is not None else num("executions")
    # "Elapsed Time per Exec (s)" (19c) / "Elap per Exec (s)" (12c) / "Elapsed per Exec"
    per_exec = to_float(
        _first_cell(table, row, "elapsed time per exec", "elap per exec", "elapsed per exec")
    )
    entry.elapsed_per_exec = entry.elapsed_per_exec if entry.elapsed_per_exec is not None else per_exec
    entry.cpu_seconds = entry.cpu_seconds if entry.cpu_seconds is not None else num("cpu time")
    entry.buffer_gets = entry.buffer_gets if entry.buffer_gets is not None else num("buffer gets")
    entry.physical_reads = entry.physical_reads if entry.physical_reads is not None else num("physical reads")
    entry.rows_processed = entry.rows_processed if entry.rows_processed is not None else num("rows processed")
    entry.parse_calls = entry.parse_calls if entry.parse_calls is not None else num("parse calls")

    pct = num("%total") or num("% total") or num("%db time")
    if pct is not None and entry.pct_db_time is None and "elapsed" in section.lower():
        entry.pct_db_time = pct

    plan_hash = table.cell(row, "plan hash")
    if plan_hash and not entry.plan_hash_value:
        entry.plan_hash_value = clean_text(plan_hash)
    module = table.cell(row, "module")
    if module and not entry.module:
        entry.module = clean_text(module)
    text = table.cell(row, "sql text")
    if text and len(clean_text(text)) > len(entry.sql_text):
        entry.sql_text = clean_text(text)

    # Derive per-execution elapsed when the report only gives totals.
    if entry.elapsed_per_exec is None and entry.elapsed_seconds is not None and entry.executions:
        entry.elapsed_per_exec = entry.elapsed_seconds / entry.executions


def _html_sql_text(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "complete list of sql text", "sql text listing"):
        for row in table.rows:
            sql_id = _extract_sql_id(table, row)
            text = clean_text(table.cell(row, "sql text") or (row[-1] if row else ""))
            if sql_id and text:
                report.sql_text[sql_id] = text
                if sql_id in report.top_sql and len(text) > len(report.top_sql[sql_id].sql_text):
                    report.top_sql[sql_id].sql_text = text
        _seen(report, "Complete List of SQL Text")
        break


def _html_instance_activity(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "instance activity stats", "instance activity statistics"):
        for row in table.rows:
            name = clean_text(table.cell(row, "statistic") or (row[0] if row else ""))
            if not name:
                continue
            total = table.cell(row, "total") or (row[1] if len(row) > 1 else "")
            report.instance_activity[name.lower()] = Metric(
                name=name,
                value=to_float(total),
                section="Instance Activity Statistics",
                raw=total,
            )
        _seen(report, "Instance Activity Statistics")
        break


_SEGMENT_STATS = [
    ("Logical Reads", "segments by logical reads"),
    ("Physical Reads", "segments by physical reads"),
    ("Row Lock Waits", "segments by row lock waits"),
    ("ITL Waits", "segments by itl waits"),
    ("Buffer Busy Waits", "segments by buffer busy waits"),
    ("Table Scans", "segments by table scans"),
    ("Direct Physical Reads", "segments by direct physical reads"),
]


def _html_segments(report: AwrReport, tables: List[HtmlTable]) -> None:
    for statistic, keywords in _SEGMENT_STATS:
        for table in find_tables(tables, keywords):
            value_idx = _segment_value_index(table)
            for row in table.rows:
                name = clean_text(table.cell(row, "object name"))
                if not name:
                    continue
                report.segments.append(
                    SegmentRow(
                        owner=clean_text(table.cell(row, "owner")),
                        segment=name,
                        segment_type=clean_text(table.cell(row, "obj. type") or table.cell(row, "object type")),
                        tablespace=clean_text(table.cell(row, "tablespace")),
                        value=to_float(row[value_idx]) if value_idx is not None and value_idx < len(row) else None,
                        pct=to_float(
                            table.cell(row, "%total")
                            or table.cell(row, "% total")
                            or table.cell(row, "% of capture")
                            or table.cell(row, "%capture")
                        ),
                        statistic=statistic,
                    )
                )
            _seen(report, "Segment Statistics")
            break


def _segment_value_index(table: HtmlTable) -> Optional[int]:
    """The metric column in a Segments table is the one after Obj. Type."""
    for key in ("logical reads", "physical reads", "row lock waits", "itl waits",
                "buffer busy waits", "table scans"):
        idx = table.column_index(key)
        if idx is not None:
            return idx
    obj_type = table.column_index("obj. type")
    if obj_type is None:
        obj_type = table.column_index("object type")
    return None if obj_type is None else obj_type + 1


_ADVISORIES = [
    ("PGA", "pga memory advisory", "estd time", "estd extra"),
    ("Buffer Cache", "buffer pool advisory", "estimated phys reads", "est phys read factor"),
    ("Shared Pool", "shared pool advisory", "est lc time saved", "estd lc time saved"),
    ("SGA Target", "sga target advisory", "est db time", "estd db time"),
    ("Java Pool", "java pool advisory", "est lc time saved", "estd lc time saved"),
]


def _html_advisories(report: AwrReport, tables: List[HtmlTable]) -> None:
    for name, keywords, *estimate_keys in _ADVISORIES:
        for table in find_tables(tables, keywords):
            rows: List[AdvisoryRow] = []
            estimate_idx = None
            estimate_label = ""
            for key in estimate_keys:
                idx = table.column_index(key)
                if idx is not None:
                    estimate_idx = idx
                    estimate_label = table.headers[idx]
                    break
            factor_idx = table.column_index("factr")
            if factor_idx is None:
                factor_idx = table.column_index("factor")
            for row in table.rows:
                rows.append(
                    AdvisoryRow(
                        size_factor=to_float(row[factor_idx]) if factor_idx is not None and factor_idx < len(row) else None,
                        size_value=to_float(row[0]) if row else None,
                        estimate=to_float(row[estimate_idx]) if estimate_idx is not None and estimate_idx < len(row) else None,
                        estimate_label=estimate_label,
                    )
                )
            if rows:
                report.advisories[name] = rows
                _seen(report, "Advisory Statistics")
            break


def _html_rac(report: AwrReport, tables: List[HtmlTable]) -> None:
    """RAC sections — Section 17.10.

    A `gc` wait event tells you blocks moved between instances; it does not tell
    you whether that is normal cache fusion or a contention problem. These three
    sections are what separate the two:

      * Global Cache Load Profile  — how much traffic there is
      * Global Cache Efficiency    — where blocks are actually being served from
      * GCS/GES workload           — how long a transfer takes (interconnect health)

    Plus the per-instance table, which is the only place instance skew shows up:
    one node carrying the workload is a service-configuration problem, not a
    database problem, and no amount of SQL tuning fixes it.
    """
    def record(name: str, raw: str, section: str, unit: str = "") -> None:
        cleaned = clean_text(name).rstrip(":").strip()
        if cleaned:
            report.global_cache[cleaned.lower()] = Metric(
                name=cleaned, value=to_float(raw), unit=unit, section=section, raw=raw
            )

    # --- Global Cache Load Profile -----------------------------------------
    for table in find_tables(tables, "global cache load profile"):
        per_second = table.column_index("per second")
        for row in table.rows:
            if not row:
                continue
            value = row[per_second] if per_second is not None and per_second < len(row) else (
                row[1] if len(row) > 1 else ""
            )
            record(row[0], value, "Global Cache Load Profile", "per second")
        _seen(report, "Global Cache Load Profile")
        break

    # --- Global Cache Efficiency Percentages -------------------------------
    for table in find_tables(tables, "global cache efficiency"):
        pair_rows = list(table.rows)
        if table.synthesized_header:
            pair_rows.insert(0, table.headers)
        for row in pair_rows:
            for i in range(0, len(row) - 1, 2):
                record(row[i], row[i + 1], "Global Cache Efficiency Percentages", "%")
        _seen(report, "Global Cache Efficiency")
        break

    # --- GCS / GES workload characteristics (latency) ----------------------
    for table in find_tables(tables, "global cache and enqueue", "gcs and ges workload",
                             "global cache workload"):
        pair_rows = list(table.rows)
        if table.synthesized_header:
            pair_rows.insert(0, table.headers)
        for row in pair_rows:
            if len(row) >= 2:
                record(row[0], row[1], "Global Cache and Enqueue Services", "ms")
        _seen(report, "Global Cache Workload Characteristics")
        break

    # --- Per-instance table (skew) -----------------------------------------
    for table in find_tables(tables, "rac statistics", "instances included",
                             "database instances"):
        for row in table.rows:
            if not row:
                continue
            entry = {
                header: row[i]
                for i, header in enumerate(table.headers)
                if i < len(row) and clean_text(row[i])
            }
            if entry:
                report.rac_instances.append(entry)
        if report.rac_instances:
            report.instance.rac = True
            report.instance.is_global_report = True
            _seen(report, "RAC Instance List")
        break


def _html_parameters(report: AwrReport, tables: List[HtmlTable]) -> None:
    for table in find_tables(tables, "init.ora parameters", "initialization parameters"):
        for row in table.rows:
            name = clean_text(table.cell(row, "parameter name") or (row[0] if row else ""))
            if not name:
                continue
            begin = clean_text(table.cell(row, "begin value") or (row[1] if len(row) > 1 else ""))
            end = clean_text(table.cell(row, "end value"))
            report.parameters[name] = begin
            if end and end != begin:
                report.changed_parameters[name] = f"{begin} -> {end}"
        _seen(report, "init.ora Parameters")
        break


# ---------------------------------------------------------------------------
# Text parsing
# ---------------------------------------------------------------------------

_TEXT_SNAP_RE = re.compile(
    r"^\s*(Begin|End)\s+Snap:\s+(\d+)\s+(\S+\s+\S+)\s+(\d+)?", re.IGNORECASE | re.MULTILINE
)
_TEXT_ELAPSED_RE = re.compile(r"^\s*Elapsed:\s+([\d,\.]+)\s*\(mins\)", re.IGNORECASE | re.MULTILINE)
_TEXT_DBTIME_RE = re.compile(r"^\s*DB Time:\s+([\d,\.]+)\s*\(mins\)", re.IGNORECASE | re.MULTILINE)


def _parse_text(raw: str) -> AwrReport:
    report = AwrReport()
    lines = raw.splitlines()

    _text_header(report, raw, lines)
    _text_snapshot(report, raw)
    _text_load_profile(report, lines)
    _text_top_events(report, lines)
    _text_time_model(report, lines)
    _text_sql_sections(report, lines)
    _text_sql_text(report, lines)
    _detect_restart(report, raw)
    return report


def _text_header(report: AwrReport, raw: str, lines: List[str]) -> None:
    info = InstanceInfo()
    # DB Name  DB Id  Unique Name  Role  Edition  Release  RAC  CDB
    for i, line in enumerate(lines[:80]):
        if re.search(r"^\s*DB Name\s+DB Id", line, re.IGNORECASE):
            for value_line in lines[i + 1: i + 4]:
                parts = value_line.split()
                if len(parts) >= 2:
                    info.db_name = parts[0]
                    info.db_id = parts[1]
                    release = re.search(r"\b(\d+\.\d+\.\d+\.\d+\.\d+)\b", value_line)
                    if release:
                        info.release = release.group(1)
                    info.rac = bool(re.search(r"\bYES\b", value_line))
                    edition = re.search(r"\b(EE|SE|SE2|XE)\b", value_line)
                    if edition:
                        info.edition = edition.group(1)
                    break
            _seen(report, "Database Instance Information")
        if re.search(r"^\s*Host Name", line, re.IGNORECASE) and "Platform" in line:
            for value_line in lines[i + 1: i + 4]:
                parts = value_line.split()
                if parts:
                    info.host = parts[0]
                    numbers = [to_float(p) for p in parts if to_float(p) is not None]
                    if len(numbers) >= 2:
                        info.cpus, info.cores = numbers[0], numbers[1]
                    if len(numbers) >= 4:
                        info.memory_gb = numbers[3]
                    break
            _seen(report, "Host Information")
        if re.search(r"^\s*Instance\s+Inst Num", line, re.IGNORECASE) or "Instance:" in line:
            match = re.search(r"Instance:\s*(\S+)", line)
            if match:
                info.instance_name = match.group(1)
    report.instance = info


def _text_snapshot(report: AwrReport, raw: str) -> None:
    snap = SnapshotInfo()
    for match in _TEXT_SNAP_RE.finditer(raw):
        which, snap_id, timestamp, sessions = match.groups()
        if which.lower() == "begin":
            snap.begin_snap = to_int(snap_id)
            snap.begin_time = timestamp
            snap.begin_sessions = to_float(sessions)
        else:
            snap.end_snap = to_int(snap_id)
            snap.end_time = timestamp
            snap.end_sessions = to_float(sessions)
    elapsed = _TEXT_ELAPSED_RE.search(raw)
    if elapsed:
        snap.elapsed_minutes = to_float(elapsed.group(1))
    db_time = _TEXT_DBTIME_RE.search(raw)
    if db_time:
        snap.db_time_minutes = to_float(db_time.group(1))
    # Require a date-shaped value so the column *header* is not mistaken for one.
    startups = re.findall(
        r"Startup Time.{0,240}?(\d{1,2}-[A-Za-z]{3}-\d{2,4}\s+\d{1,2}:\d{2}(?::\d{2})?)",
        raw,
        re.IGNORECASE | re.DOTALL,
    )
    if startups:
        snap.startup_time_begin = startups[0]
        snap.startup_time_end = startups[-1]
    if snap.begin_snap is not None:
        _seen(report, "Snapshot Information")
    report.snapshot = snap


def _text_block(lines: List[str], header_pattern: str, max_lines: int = 80) -> List[str]:
    """Return the lines of a text-report section starting at a heading match."""
    regex = re.compile(header_pattern, re.IGNORECASE)
    for i, line in enumerate(lines):
        if regex.search(line):
            block: List[str] = []
            for candidate in lines[i + 1: i + 1 + max_lines]:
                if re.match(r"^\s*-{10,}\s*$", candidate) and block:
                    break
                block.append(candidate)
            return block
    return []


def _text_load_profile(report: AwrReport, lines: List[str]) -> None:
    block = _text_block(lines, r"^\s*Load Profile")
    if not block:
        return
    for line in block:
        # Text reports right-align the label, so leading whitespace is arbitrary;
        # the stable anchor is "<label>: <number>".
        match = re.match(r"^\s*([A-Za-z][\w \-\(\)/\.%]*?):\s+([\d,\.]+)", line)
        if match:
            name = match.group(1).strip()
            report.load_profile[name.lower()] = Metric(
                name=name,
                value=to_float(match.group(2)),
                unit="per second",
                section="Load Profile",
                raw=match.group(2),
            )
    if report.load_profile:
        _seen(report, "Load Profile")


def _text_top_events(report: AwrReport, lines: List[str]) -> None:
    block = _text_block(lines, r"Top \d+ (Foreground|Timed) Events", max_lines=30)
    if not block:
        return
    events: List[WaitEventRow] = []
    for line in block:
        if not line.strip() or set(line.strip()) <= {"-", "~"}:
            continue
        # event name (may contain spaces) then 4-5 numeric-ish columns
        match = re.match(
            r"^(?P<event>.{1,35}?)\s{2,}(?P<waits>[\d,]+)\s+(?P<time>[\d,\.]+)\s+"
            r"(?P<avg>[\d,\.]+)\s+(?P<pct>[\d,\.]+)\s*(?P<cls>[A-Za-z /]+)?\s*$",
            line,
        )
        if match:
            events.append(
                WaitEventRow(
                    event=match.group("event").strip(),
                    waits=to_float(match.group("waits")),
                    total_wait_seconds=to_float(match.group("time")),
                    avg_wait_ms=to_float(match.group("avg")),
                    pct_db_time=to_float(match.group("pct")),
                    wait_class=(match.group("cls") or "").strip(),
                )
            )
    if events:
        report.foreground_events = events
        _seen(report, "Top Foreground Events")


def _text_time_model(report: AwrReport, lines: List[str]) -> None:
    block = _text_block(lines, r"^\s*Time Model Statistics", max_lines=40)
    for line in block:
        match = re.match(r"^(?P<name>[a-zA-Z][\w \-/\(\)]+?)\s{2,}(?P<time>[\d,\.]+)\s+(?P<pct>[\d,\.]+)\s*$", line)
        if match:
            name = match.group("name").strip()
            report.time_model[name.lower()] = Metric(
                name=name,
                value=to_float(match.group("time")),
                unit="s",
                section="Time Model Statistics",
                raw=match.group("time"),
            )
            report.time_model[name.lower() + " %"] = Metric(
                name=name + " % of DB Time",
                value=to_float(match.group("pct")),
                unit="%",
                section="Time Model Statistics",
                raw=match.group("pct"),
            )
    if report.time_model:
        _seen(report, "Time Model Statistics")


def _text_sql_sections(report: AwrReport, lines: List[str]) -> None:
    """Text AWR lists SQL_ID at the end of each statement block."""
    joined = "\n".join(lines)
    for section, pattern in [
        ("SQL ordered by Elapsed Time", r"SQL ordered by Elapsed Time"),
        ("SQL ordered by CPU Time", r"SQL ordered by CPU Time"),
        ("SQL ordered by Gets", r"SQL ordered by Gets"),
        ("SQL ordered by Executions", r"SQL ordered by Executions"),
    ]:
        if not re.search(pattern, joined, re.IGNORECASE):
            continue
        block = _text_block(lines, pattern, max_lines=200)
        for line in block:
            match = re.match(
                r"^\s*(?P<elapsed>[\d,\.]+)\s+(?P<execs>[\d,]+)\s+(?P<per_exec>[\d,\.]+)\s+"
                r"(?P<pct>[\d,\.]+)\s+[\d,\.]+\s+[\d,\.]+\s+(?P<sql_id>[0-9a-z]{13})",
                line,
            )
            if match:
                sql_id = match.group("sql_id")
                entry = report.top_sql.setdefault(sql_id, TopSqlRow(sql_id=sql_id))
                entry.sections.append(section)
                if entry.elapsed_seconds is None:
                    entry.elapsed_seconds = to_float(match.group("elapsed"))
                    entry.executions = to_float(match.group("execs"))
                    entry.elapsed_per_exec = to_float(match.group("per_exec"))
                    entry.pct_db_time = to_float(match.group("pct"))
        _seen(report, section)


def _text_sql_text(report: AwrReport, lines: List[str]) -> None:
    joined = "\n".join(lines)
    if not re.search(r"Complete List of SQL Text", joined, re.IGNORECASE):
        return
    start = next(
        i for i, line in enumerate(lines) if re.search(r"Complete List of SQL Text", line, re.IGNORECASE)
    )
    current_id = ""
    buffer: List[str] = []
    for line in lines[start + 1:]:
        match = re.match(r"^\s*([0-9a-z]{13})\s*$", line)
        if match:
            if current_id and buffer:
                report.sql_text[current_id] = clean_text(" ".join(buffer))
            current_id, buffer = match.group(1), []
            continue
        if re.search(r"^\s*(End of Report|-{20,})", line) and current_id:
            break
        if current_id:
            buffer.append(line)
    if current_id and buffer:
        report.sql_text[current_id] = clean_text(" ".join(buffer))
    for sql_id, text in report.sql_text.items():
        entry = report.top_sql.setdefault(sql_id, TopSqlRow(sql_id=sql_id))
        if len(text) > len(entry.sql_text):
            entry.sql_text = text
    if report.sql_text:
        _seen(report, "Complete List of SQL Text")


# ---------------------------------------------------------------------------

def _finalise_sections(report: AwrReport) -> None:
    found = " | ".join(report.sections_found).lower()
    report.sections_missing = [
        section for section in EXPECTED_SECTIONS if section.lower() not in found
    ]
