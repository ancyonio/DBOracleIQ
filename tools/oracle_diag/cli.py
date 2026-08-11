"""Command-line entry point for the Oracle diagnostics toolchain.

Evidence commands (read an artefact Oracle produced):

    python -m oracle_diag analyze  awrrpt.html --repo . [--format md|json]
    python -m oracle_diag compare  baseline.html current.html
    python -m oracle_diag trend    snap1.html snap2.html snap3.html
    python -m oracle_diag ash      ashrpt.html
    python -m oracle_diag addm     addmrpt.txt [--awr awrrpt.html]
    python -m oracle_diag plan     xplan.txt
    python -m oracle_diag sqlmon   sqlmon.txt
    python -m oracle_diag hprof    profile.txt
    python -m oracle_diag conformance awrrpt.html [--expect e.json | --write-expect e.json]

Repository commands (read your code):

    python -m oracle_diag scan     --repo .            # unsafe dynamic SQL
    python -m oracle_diag graph    --repo . [--object BILLING_CHARGES]
    python -m oracle_diag lint     --repo . --target 19c
    python -m oracle_diag index    --repo .
    python -m oracle_diag sqlid    "select * from dual"

The `analyze` pipeline is fixed and deliberate (Section 29):

    parse -> validity gate -> redact -> rank by DB Time -> correlate to code
          -> findings -> compact report

The raw report never reaches a model; only the rendered pack does.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from . import findings as findings_mod
from . import report as report_mod
from .addm_parser import NotAnAddmReport, compare_with_findings, parse_addm
from .addm_parser import summarize as summarize_addm
from .ash_parser import parse_ash, summarize
from .awr_parser import NotAnAwrReport, parse_awr
from .compare import compare, comparison_findings
from .conformance import (
    build_manifest,
    check_expectations,
    expectation_template,
    load_expectations,
    render_manifest,
)
from .correlate import build_repo_index, compute_sql_id, correlate
from .dbtime import profile_workload
from .depgraph import build_graph
from .depgraph import summarize as summarize_graph
from .profilers import (
    NotAnHprofReport,
    NotASqlMonitorReport,
    parse_hprof,
    parse_sql_monitor,
    summarize_hprof,
    summarize_sql_monitor,
)
from .redact import RedactionPolicy, redact_report
from .security_scan import scan_repository
from .security_scan import summarize as summarize_scan
from .validity import check_validity
from .version_lint import lint_repository
from .version_lint import summarize as summarize_lint
from .xplan_parser import EstimatesOnlyPlan, NotAnExecutionPlan, parse_plan
from .xplan_parser import summarize as summarize_plan

EXIT_OK = 0
EXIT_FINDINGS = 1          # analysis succeeded and found blocking problems
EXIT_INVALID_WINDOW = 2
EXIT_BAD_INPUT = 3


def _parse_window(value: Optional[str]):
    if not value:
        return None
    try:
        start, end = value.split("..")
        fmt = "%Y-%m-%d %H:%M"
        return datetime.strptime(start.strip(), fmt), datetime.strptime(end.strip(), fmt)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "--problem-window must look like '2026-08-10 09:00..2026-08-10 10:00'"
        ) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oracle_diag",
        description="Deterministic Oracle diagnostics. Numbers are parsed, never recalled.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def with_out(p):
        p.add_argument("--out", default=None, help="Write output to this file instead of stdout")
        return p

    # --- evidence ---------------------------------------------------------
    analyze = with_out(sub.add_parser("analyze", help="Analyse one AWR report"))
    analyze.add_argument("report")
    analyze.add_argument("--repo", default=None, help="Repository root for SQL_ID -> code correlation")
    analyze.add_argument("--format", choices=("md", "json"), default="md")
    analyze.add_argument("--problem-window", default=None,
                         help="The period actually complained about: '2026-08-10 09:00..2026-08-10 10:00'")
    analyze.add_argument("--rac-problem", action="store_true",
                         help="The reported problem is cluster-wide; require a global report")
    analyze.add_argument("--no-redact", action="store_true",
                         help="Local-only analysis. Never use when output reaches an external model.")
    analyze.add_argument("--redact-objects", action="store_true",
                         help="Also tokenise object names (breaks code correlation)")

    compare_cmd = with_out(sub.add_parser("compare", help="Baseline vs current AWR"))
    compare_cmd.add_argument("baseline")
    compare_cmd.add_argument("current")
    compare_cmd.add_argument("--repo", default=None)
    compare_cmd.add_argument("--no-redact", action="store_true")

    trend = with_out(sub.add_parser("trend", help="Trend across three or more consecutive AWR reports"))
    trend.add_argument("reports", nargs="+")
    trend.add_argument("--no-redact", action="store_true")

    ash_cmd = with_out(sub.add_parser("ash", help="Summarise an ASH report"))
    ash_cmd.add_argument("report")

    addm_cmd = with_out(sub.add_parser("addm", help="Ingest an ADDM report and compare it with our ranking"))
    addm_cmd.add_argument("report")
    addm_cmd.add_argument("--awr", default=None, help="AWR report to form an independent view from")
    addm_cmd.add_argument("--repo", default=None)

    plan_cmd = with_out(sub.add_parser("plan", help="Analyse DBMS_XPLAN DISPLAY_CURSOR output"))
    plan_cmd.add_argument("plan")

    sqlmon_cmd = with_out(sub.add_parser("sqlmon", help="Analyse a SQL Monitor report"))
    sqlmon_cmd.add_argument("report")

    hprof_cmd = with_out(sub.add_parser("hprof", help="Analyse DBMS_HPROF / plshprof output"))
    hprof_cmd.add_argument("report")

    conf = with_out(sub.add_parser(
        "conformance",
        help="Show exactly what the parser extracted, to validate it against a real report",
    ))
    conf.add_argument("report")
    conf.add_argument("--expect", default=None, help="Assert against a recorded expectation file")
    conf.add_argument("--write-expect", default=None, help="Write a hand-checkable expectation template")

    # --- repository -------------------------------------------------------
    scan = with_out(sub.add_parser("scan", help="Scan for unsafe dynamic SQL and privilege problems"))
    scan.add_argument("--repo", default=".")
    scan.add_argument("--fail-on", choices=("critical", "high", "medium", "never"), default="high",
                      help="Exit non-zero at or above this severity (default: high)")

    graph = with_out(sub.add_parser("graph", help="Build the object dependency graph"))
    graph.add_argument("--repo", default=".")
    graph.add_argument("--object", default=None, help="Show the blast radius of changing this object")

    lint = with_out(sub.add_parser("lint", help="Check code against a target Oracle version"))
    lint.add_argument("--repo", default=".")
    lint.add_argument("--target", default="19c", help="Target release, e.g. 11g, 12.2, 19c, 23ai")
    lint.add_argument("--strict", action="store_true", help="Also fail on deprecated constructs")

    index_cmd = sub.add_parser("index", help="Show which statements are correlatable to a SQL_ID")
    index_cmd.add_argument("--repo", default=".")

    sqlid_cmd = sub.add_parser("sqlid", help="Compute Oracle's SQL_ID for a statement")
    sqlid_cmd.add_argument("sql", help="SQL text, or '-' to read stdin")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    handler = {
        "analyze": _cmd_analyze,
        "compare": _cmd_compare,
        "trend": _cmd_trend,
        "ash": _cmd_ash,
        "addm": _cmd_addm,
        "plan": _cmd_plan,
        "sqlmon": _cmd_sqlmon,
        "hprof": _cmd_hprof,
        "conformance": _cmd_conformance,
        "scan": _cmd_scan,
        "graph": _cmd_graph,
        "lint": _cmd_lint,
        "index": _cmd_index,
        "sqlid": _cmd_sqlid,
    }.get(args.command)
    return handler(args) if handler else EXIT_BAD_INPUT


# ---------------------------------------------------------------------------

def _emit(text: str, out: Optional[str]) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"Written: {out}", file=sys.stderr)
    else:
        print(text)


def _policy(args) -> RedactionPolicy:
    if getattr(args, "no_redact", False):
        return RedactionPolicy.local_only()
    policy = RedactionPolicy()
    if getattr(args, "redact_objects", False):
        policy.object_names = True
    return policy


def _load(path: str):
    """Parse an AWR report, converting parser errors into a CLI exit."""
    try:
        return parse_awr(path), None
    except NotAnAwrReport as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return None, EXIT_BAD_INPUT
    except OSError as exc:
        print(f"ERROR: cannot read {path}: {exc}", file=sys.stderr)
        return None, EXIT_BAD_INPUT


# ---------------------------------------------------------------------------

def _cmd_analyze(args) -> int:
    report, error = _load(args.report)
    if error:
        return error

    verdict = check_validity(
        report,
        problem_window=_parse_window(args.problem_window),
        rac_problem=args.rac_problem,
    )
    redact_report(report, _policy(args))

    profile = profile_workload(report)
    correlation = None
    if args.repo and verdict.analyzable:
        correlation = correlate(report, build_repo_index(args.repo))

    results = findings_mod.build_findings(report, profile, correlation) if verdict.analyzable else []
    undetermined = findings_mod.not_determinable(report, correlation)

    renderer = report_mod.render_json if args.format == "json" else report_mod.render_markdown
    _emit(renderer(report, verdict, profile, results, correlation, undetermined), args.out)
    return EXIT_OK if verdict.analyzable else EXIT_INVALID_WINDOW


def _cmd_compare(args) -> int:
    baseline, error = _load(args.baseline)
    if error:
        return error
    current, error = _load(args.current)
    if error:
        return error

    policy = _policy(args)
    redact_report(baseline, policy)
    redact_report(current, policy)
    if args.repo:
        correlate(current, build_repo_index(args.repo))

    result = compare(baseline, current)
    _emit(report_mod.render_comparison_markdown(result, comparison_findings(result)), args.out)
    return EXIT_OK


def _cmd_trend(args) -> int:
    """Multi-snapshot ingestion: a set of consecutive windows, not one file."""
    if len(args.reports) < 2:
        print("ERROR: trend needs at least two reports", file=sys.stderr)
        return EXIT_BAD_INPUT

    policy = _policy(args)
    rows = []
    for path in args.reports:
        report, error = _load(path)
        if error:
            return error
        redact_report(report, policy)
        verdict = check_validity(report)
        profile = profile_workload(report)
        rows.append((path, report, verdict, profile))

    out: List[str] = ["# AWR Trend", "", f"{len(rows)} consecutive window(s).", ""]
    out.append("| Window | Snapshots | Elapsed (min) | DB Time (min) | AAS | DB CPU % | Profile | Validity |")
    out.append("|---|---|---:|---:|---:|---:|---|---|")
    for path, report, verdict, profile in rows:
        snap = report.snapshot
        out.append(
            f"| `{Path(path).name}` | {snap.begin_snap}–{snap.end_snap} | "
            f"{snap.elapsed_minutes if snap.elapsed_minutes is None else round(snap.elapsed_minutes, 1)} | "
            f"{snap.db_time_minutes if snap.db_time_minutes is None else round(snap.db_time_minutes, 1)} | "
            f"{'n/a' if report.average_active_sessions is None else round(report.average_active_sessions, 2)} | "
            f"{'n/a' if profile.db_cpu_pct is None else round(profile.db_cpu_pct, 1)} | "
            f"{profile.classification} | {verdict.status} |"
        )
    out.append("")

    valid = [r for r in rows if r[2].analyzable]
    if len(valid) >= 2:
        first_aas = valid[0][1].average_active_sessions
        last_aas = valid[-1][1].average_active_sessions
        if first_aas and last_aas:
            change = (last_aas - first_aas) / first_aas * 100
            out.append(
                f"Average Active Sessions moved {change:+.0f}% across the series "
                f"({first_aas:.2f} -> {last_aas:.2f})."
            )
            out.append("")
    invalid = [r for r in rows if not r[2].analyzable]
    if invalid:
        out.append("**Windows excluded from the trend** (unrepresentative):")
        out.append("")
        for path, _, verdict, _ in invalid:
            out.append(f"- `{Path(path).name}` — {verdict.reasons[0] if verdict.reasons else verdict.status}")
        out.append("")
    out.append(
        "*A trend across windows shows direction, not cause. Use `compare` on the two "
        "windows that bracket a change to attribute it.*"
    )
    out.append("")
    out.append(report_mod.LICENSING_NOTE)
    _emit("\n".join(out), args.out)
    return EXIT_OK


def _cmd_ash(args) -> int:
    try:
        _emit(summarize(parse_ash(args.report)), args.out)
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_OK


def _cmd_addm(args) -> int:
    try:
        addm = parse_addm(args.report)
    except (NotAnAddmReport, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT

    comparison = None
    if args.awr:
        report, error = _load(args.awr)
        if error:
            return error
        profile = profile_workload(report)
        correlation = correlate(report, build_repo_index(args.repo)) if args.repo else None
        comparison = compare_with_findings(
            addm, findings_mod.build_findings(report, profile, correlation)
        )
    _emit(summarize_addm(addm, comparison), args.out)
    return EXIT_OK


def _cmd_plan(args) -> int:
    try:
        _emit(summarize_plan(parse_plan(args.plan)), args.out)
    except EstimatesOnlyPlan as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    except (NotAnExecutionPlan, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_OK


def _cmd_sqlmon(args) -> int:
    try:
        _emit(summarize_sql_monitor(parse_sql_monitor(args.report)), args.out)
    except (NotASqlMonitorReport, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_OK


def _cmd_hprof(args) -> int:
    try:
        _emit(summarize_hprof(parse_hprof(args.report)), args.out)
    except (NotAnHprofReport, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_OK


def _cmd_conformance(args) -> int:
    report, error = _load(args.report)
    if error:
        return error

    if args.write_expect:
        Path(args.write_expect).write_text(
            json.dumps(expectation_template(report), indent=2), encoding="utf-8"
        )
        print(f"Written: {args.write_expect}", file=sys.stderr)
        print(
            "Check every value in that file against the report by eye, correct anything "
            "wrong, then commit it and use --expect in CI.",
            file=sys.stderr,
        )
        return EXIT_OK

    if args.expect:
        result = check_expectations(report, load_expectations(args.expect))
        _emit(render_manifest(result.manifest, result.mismatches), args.out)
        return EXIT_OK if result.ok else EXIT_FINDINGS

    _emit(render_manifest(build_manifest(report)), args.out)
    return EXIT_OK


def _cmd_scan(args) -> int:
    result = scan_repository(args.repo)
    _emit(summarize_scan(result, args.repo), args.out)
    if args.fail_on == "never":
        return EXIT_OK
    threshold = {"critical": ("CRITICAL",), "high": ("CRITICAL", "HIGH"),
                 "medium": ("CRITICAL", "HIGH", "MEDIUM")}[args.fail_on]
    breaches = [f for f in result.findings if f.severity in threshold]
    if breaches:
        print(f"{len(breaches)} finding(s) at or above {args.fail_on.upper()}", file=sys.stderr)
        return EXIT_FINDINGS
    return EXIT_OK


def _cmd_graph(args) -> int:
    _emit(summarize_graph(build_graph(args.repo), focus=args.object), args.out)
    return EXIT_OK


def _cmd_lint(args) -> int:
    result = lint_repository(args.repo, target=args.target)
    _emit(summarize_lint(result), args.out)
    if result.errors:
        print(f"{len(result.errors)} feature(s) exceed target {args.target}", file=sys.stderr)
        return EXIT_FINDINGS
    if args.strict and any(f.severity == "WARNING" for f in result.findings):
        print("deprecated constructs present (--strict)", file=sys.stderr)
        return EXIT_FINDINGS
    return EXIT_OK


def _cmd_index(args) -> int:
    index = build_repo_index(args.repo)
    stats = index.stats()
    print(f"Files indexed:      {stats['files_indexed']}")
    print(f"Statements indexed: {stats['statements_indexed']}")
    print(f"Dynamic SQL sites:  {stats['dynamic_sql_sites']}")
    for path, line, snippet in index.dynamic_sql_sites[:20]:
        print(f"  {path}:{line}  {snippet}")
    return EXIT_OK


def _cmd_sqlid(args) -> int:
    sql = sys.stdin.read() if args.sql == "-" else args.sql
    print(compute_sql_id(sql.strip().rstrip(";")))
    return EXIT_OK
