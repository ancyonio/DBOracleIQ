"""Parser conformance harness — the answer to "has this been tested against a
real AWR report?"

The test suite runs against synthetic fixtures. Synthetic fixtures prove the
*logic* is right; they cannot prove the parser survives what Oracle actually
emits, whose table summaries, column headers and anchor names drift between
11g, 12c, 19c, 21c and 23ai.

This module closes that gap without requiring a production database in CI. A
DBA runs one command against a report they already have:

    python -m oracle_diag conformance awrrpt_1_48120_48121.html

and gets an extraction manifest: every section the parser looked for, whether
it was found, and the exact value pulled from each key cell — next to the raw
cell text it came from. Checking ~30 numbers against the report on screen takes
a few minutes and either validates the parser for that Oracle version or
produces a precise bug report.

To make it repeatable, record the expected values once and assert them forever:

    python -m oracle_diag conformance awr.html --write-expect expect.json
    # (hand-check expect.json against the report, correct anything wrong)
    python -m oracle_diag conformance awr.html --expect expect.json   # exit 1 on drift
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .awr_parser import EXPECTED_SECTIONS
from .model import AwrReport

#: (label, dotted-ish accessor, unit) for the values a human can eyeball fastest.
_HEADLINE_CHECKS: List[Tuple[str, str, str]] = [
    ("DB name", "instance.db_name", ""),
    ("Instance name", "instance.instance_name", ""),
    ("Instance number", "instance.instance_number", ""),
    ("Oracle release", "instance.release", ""),
    ("RAC", "instance.rac", ""),
    ("Host CPUs", "instance.cpus", ""),
    ("Host cores", "instance.cores", ""),
    ("Begin snapshot", "snapshot.begin_snap", ""),
    ("End snapshot", "snapshot.end_snap", ""),
    ("Elapsed", "snapshot.elapsed_minutes", "min"),
    ("DB Time", "snapshot.db_time_minutes", "min"),
    ("Instance restart detected", "snapshot.restart_detected", ""),
]


@dataclass
class ConformanceResult:
    manifest: Dict[str, Any]
    mismatches: List[str]

    @property
    def ok(self) -> bool:
        return not self.mismatches


def _resolve(report: AwrReport, path: str) -> Any:
    obj: Any = report
    for part in path.split("."):
        obj = getattr(obj, part, None)
        if obj is None:
            return None
    return obj


def build_manifest(report: AwrReport) -> Dict[str, Any]:
    """Everything the parser extracted, with provenance, in a checkable shape."""
    headline: Dict[str, Any] = {}
    for label, path, unit in _HEADLINE_CHECKS:
        value = _resolve(report, path)
        headline[label] = {"value": value, "unit": unit}
    headline["Average Active Sessions"] = {
        "value": report.average_active_sessions,
        "unit": "",
        "derived_from": "DB Time / Elapsed — check the arithmetic, not the report",
    }

    sections = {
        name: ("FOUND" if name not in report.sections_missing else "NOT FOUND")
        for name in EXPECTED_SECTIONS
    }

    load_profile = {
        metric.name: {"parsed": metric.value, "raw_cell": metric.raw, "unit": metric.unit}
        for metric in report.load_profile.values()
    }
    time_model = {
        metric.name: {"parsed": metric.value, "raw_cell": metric.raw}
        for metric in report.time_model.values()
        if not metric.name.endswith("% of DB Time")
    }
    events = [
        {
            "event": e.event,
            "waits": e.waits,
            "total_wait_seconds": e.total_wait_seconds,
            "avg_wait_ms": e.avg_wait_ms,
            "pct_db_time": e.pct_db_time,
            "wait_class": e.wait_class,
        }
        for e in report.foreground_events
    ]
    top_sql = [
        {
            "sql_id": r.sql_id,
            "elapsed_seconds": r.elapsed_seconds,
            "executions": r.executions,
            "elapsed_per_exec": r.elapsed_per_exec,
            "buffer_gets": r.buffer_gets,
            "plan_hash_value": r.plan_hash_value,
            "pct_db_time": r.pct_db_time,
            "sections": sorted(set(r.sections)),
            "sql_text_present": bool(r.sql_text),
        }
        for r in sorted(
            report.top_sql.values(), key=lambda r: -(r.elapsed_seconds or 0)
        )[:10]
    ]

    return {
        "source": report.source_path,
        "format": report.source_format,
        "report_kind": report.report_kind,
        "headline": headline,
        "sections": sections,
        "sections_found_count": len(report.sections_found),
        "sections_missing": report.sections_missing,
        "parse_warnings": report.parse_warnings,
        "load_profile": load_profile,
        "time_model": time_model,
        "foreground_events": events,
        "efficiency_ratios_parsed_but_quarantined": {
            m.name: m.value for m in report.efficiency_ratios.values()
        },
        "top_sql": top_sql,
        "segment_rows": len(report.segments),
        "advisories": {k: len(v) for k, v in report.advisories.items()},
        "parameters_parsed": len(report.parameters),
        "changed_parameters": report.changed_parameters,
    }


# ---------------------------------------------------------------------------
# Expectation checking
# ---------------------------------------------------------------------------

def expectation_template(report: AwrReport) -> Dict[str, Any]:
    """A minimal, hand-checkable expectation file.

    Deliberately small: a DBA should be able to verify every value in it
    against the report in a couple of minutes. Large expectation files do not
    get checked, and an unchecked expectation file proves nothing.
    """
    manifest = build_manifest(report)
    events = {e["event"]: e["pct_db_time"] for e in manifest["foreground_events"]}
    sql = {r["sql_id"]: r["elapsed_per_exec"] for r in manifest["top_sql"][:5]}
    return {
        "_note": (
            "Check every value below against the report by eye, correct anything "
            "wrong, then commit this file. `conformance --expect` will assert it "
            "forever after."
        ),
        "headline": {k: v["value"] for k, v in manifest["headline"].items()},
        "foreground_event_pct_db_time": events,
        "top_sql_elapsed_per_exec": sql,
        "sections_found_count": manifest["sections_found_count"],
    }


def check_expectations(report: AwrReport, expected: Dict[str, Any]) -> ConformanceResult:
    manifest = build_manifest(report)
    mismatches: List[str] = []

    def compare(label: str, want: Any, got: Any) -> None:
        if want is None:
            return
        if isinstance(want, (int, float)) and isinstance(got, (int, float)):
            if abs(float(want) - float(got)) > max(abs(float(want)) * 1e-6, 1e-6):
                mismatches.append(f"{label}: expected {want}, parsed {got}")
        elif str(want) != str(got):
            mismatches.append(f"{label}: expected {want!r}, parsed {got!r}")

    for key, want in (expected.get("headline") or {}).items():
        got = manifest["headline"].get(key, {}).get("value")
        compare(f"headline.{key}", want, got)

    parsed_events = {e["event"]: e["pct_db_time"] for e in manifest["foreground_events"]}
    for event, want in (expected.get("foreground_event_pct_db_time") or {}).items():
        if event not in parsed_events:
            mismatches.append(f"foreground event {event!r} not found in the parsed report")
        else:
            compare(f"event[{event}].pct_db_time", want, parsed_events[event])

    parsed_sql = {r["sql_id"]: r["elapsed_per_exec"] for r in manifest["top_sql"]}
    for sql_id, want in (expected.get("top_sql_elapsed_per_exec") or {}).items():
        if sql_id not in parsed_sql:
            mismatches.append(f"SQL_ID {sql_id} not found in the parsed top SQL")
        else:
            compare(f"sql[{sql_id}].elapsed_per_exec", want, parsed_sql[sql_id])

    want_sections = expected.get("sections_found_count")
    if want_sections is not None and want_sections != manifest["sections_found_count"]:
        mismatches.append(
            f"sections_found_count: expected {want_sections}, parsed "
            f"{manifest['sections_found_count']} — a section stopped matching, "
            "which usually means a version-specific heading or summary changed"
        )

    return ConformanceResult(manifest, mismatches)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_manifest(manifest: Dict[str, Any], mismatches: Optional[List[str]] = None) -> str:
    out: List[str] = ["# Parser Conformance Manifest", ""]
    out.append(f"Source: `{manifest['source']}` ({manifest['format']}, {manifest['report_kind']})")
    out.append("")
    out.append(
        "> Check each parsed value below against the report itself. Anything wrong here "
        "is a parser bug for this Oracle version — please report the section and the "
        "raw cell text."
    )
    out.append("")

    out.append("## Headline values")
    out.append("")
    out.append("| Value | Parsed | Unit |")
    out.append("|---|---|---|")
    for label, entry in manifest["headline"].items():
        value = entry["value"]
        out.append(f"| {label} | {'not present' if value is None else value} | {entry.get('unit', '')} |")
    out.append("")

    found = sum(1 for v in manifest["sections"].values() if v == "FOUND")
    out.append(f"## Section detection — {found}/{len(manifest['sections'])} located")
    out.append("")
    out.append("| Section | Status |")
    out.append("|---|---|")
    for name, status in manifest["sections"].items():
        out.append(f"| {name} | {status} |")
    out.append("")
    if manifest["parse_warnings"]:
        out.append("**Parse warnings:** " + "; ".join(manifest["parse_warnings"]))
        out.append("")

    out.append("## Load Profile — parsed value vs the raw cell it came from")
    out.append("")
    out.append("| Metric | Parsed | Raw cell |")
    out.append("|---|---:|---|")
    for name, entry in manifest["load_profile"].items():
        out.append(f"| {name} | {entry['parsed']} | `{entry['raw_cell']}` |")
    out.append("")

    out.append("## Time Model")
    out.append("")
    out.append("| Statistic | Parsed (s) | Raw cell |")
    out.append("|---|---:|---|")
    for name, entry in manifest["time_model"].items():
        out.append(f"| {name} | {entry['parsed']} | `{entry['raw_cell']}` |")
    out.append("")

    out.append("## Foreground events")
    out.append("")
    out.append("| Event | Waits | Total (s) | Avg (ms) | % DB Time | Class |")
    out.append("|---|---:|---:|---:|---:|---|")
    for e in manifest["foreground_events"]:
        out.append(
            f"| {e['event']} | {e['waits']} | {e['total_wait_seconds']} | "
            f"{e['avg_wait_ms']} | {e['pct_db_time']} | {e['wait_class']} |"
        )
    out.append("")

    out.append("## Top SQL")
    out.append("")
    out.append("| SQL_ID | Elapsed (s) | Execs | s/exec | Gets | Plan hash | Sections |")
    out.append("|---|---:|---:|---:|---:|---|---|")
    for r in manifest["top_sql"]:
        out.append(
            f"| `{r['sql_id']}` | {r['elapsed_seconds']} | {r['executions']} | "
            f"{r['elapsed_per_exec']} | {r['buffer_gets']} | {r['plan_hash_value']} | "
            f"{len(r['sections'])} |"
        )
    out.append("")

    ratios = manifest["efficiency_ratios_parsed_but_quarantined"]
    if ratios:
        out.append("## Instance Efficiency (parsed, quarantined — never used as evidence)")
        out.append("")
        out.append(", ".join(f"{k} = {v}" for k, v in ratios.items()))
        out.append("")

    out.append("## Other sections")
    out.append("")
    out.append(f"- Segment rows parsed: {manifest['segment_rows']}")
    out.append(f"- Advisories parsed: {manifest['advisories'] or 'none'}")
    out.append(f"- Parameters parsed: {manifest['parameters_parsed']}")
    if manifest["changed_parameters"]:
        out.append(f"- Changed parameters: {manifest['changed_parameters']}")
    out.append("")

    if mismatches is not None:
        out.append("## Expectation check")
        out.append("")
        if mismatches:
            out.append(f"**{len(mismatches)} mismatch(es):**")
            out.append("")
            for m in mismatches:
                out.append(f"- {m}")
        else:
            out.append("All expected values matched.")
        out.append("")
    return "\n".join(out)


def load_expectations(path: str | Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
