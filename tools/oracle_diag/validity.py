"""AWR report validity gate — Section 17.3.

Runs *before* any analysis. If the window cannot support conclusions, the
correct output is "AWR window is not representative. Requires a targeted
snapshot/ASH window." — not a list of recommendations. This module is what
makes that refusal deterministic instead of a matter of model judgement.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from .model import AwrReport, ValidityVerdict

# Thresholds are deliberately conservative and explicit so a site can tune them.
MIN_ELAPSED_MINUTES = 10.0        # below this, sampling noise dominates
MAX_ELAPSED_MINUTES = 120.0       # above this, spikes are averaged away
HARD_MAX_ELAPSED_MINUTES = 360.0  # 6h+ windows cannot localise an incident
IDLE_AAS_THRESHOLD = 0.5          # AAS below this = near-idle instance

_TIMESTAMP_FORMATS = (
    "%d-%b-%y %H:%M:%S",
    "%d-%b-%Y %H:%M:%S",
    "%d-%b-%y %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M:%S",
)


def parse_timestamp(value: str) -> Optional[datetime]:
    text = (value or "").strip()
    if not text:
        return None
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def check_validity(
    report: AwrReport,
    problem_window: Optional[tuple[datetime, datetime]] = None,
    rac_problem: bool = False,
) -> ValidityVerdict:
    """Classify the report window as VALID / QUESTIONABLE / INVALID.

    ``problem_window`` is the period the user actually complained about; when
    supplied, a report that does not overlap it is INVALID regardless of how
    healthy its own numbers look.
    """
    verdict = ValidityVerdict()
    snap = report.snapshot

    # --- the report must actually be an AWR-style workload report ----------
    if report.report_kind in ("addm", "awr-sql"):
        verdict.add(
            "QUESTIONABLE",
            f"Input is a {report.report_kind.upper()} report, not a full AWR workload report; "
            "instance-wide ranking by DB Time is not possible from it.",
        )
    if report.report_kind == "statspack":
        verdict.add(
            "QUESTIONABLE",
            "Statspack input: no Time Model or ASH data, so DB Time attribution is "
            "coarser than AWR. Findings must be labelled accordingly.",
        )
    if report.report_kind == "awr-diff":
        verdict.add(
            "INVALID",
            "This is an AWR Compare Periods report (awrddrpt), which interleaves two "
            "windows in every table. Analysing it as a single window would mix them. "
            "Supply the two underlying AWR reports and use `oracle_diag compare`, which "
            "normalises per execution before declaring a regression.",
        )

    # --- elapsed window ----------------------------------------------------
    elapsed = snap.elapsed_minutes
    if elapsed is None:
        verdict.add("INVALID", "Elapsed time not present in the report header — cannot normalise any metric.")
    else:
        if elapsed >= HARD_MAX_ELAPSED_MINUTES:
            verdict.add(
                "INVALID",
                f"Snapshot window is {elapsed:.0f} minutes. A window this long averages away "
                "incidents; request a snapshot pair bracketing the problem period.",
            )
        elif elapsed > MAX_ELAPSED_MINUTES:
            verdict.add(
                "QUESTIONABLE",
                f"Snapshot window is {elapsed:.0f} minutes (> {MAX_ELAPSED_MINUTES:.0f}); "
                "short spikes may be hidden. Corroborate with ASH.",
            )
        elif elapsed < MIN_ELAPSED_MINUTES:
            verdict.add(
                "QUESTIONABLE",
                f"Snapshot window is only {elapsed:.1f} minutes; per-second rates are "
                "statistically fragile at this size.",
            )

    # --- instance restart between snapshots --------------------------------
    if snap.restart_detected:
        verdict.add(
            "INVALID",
            "Instance restarted between snapshots "
            f"({snap.restart_evidence or 'startup time differs'}). Cumulative statistics reset, "
            "so every delta in this report is invalid.",
        )

    # --- snapshot continuity ------------------------------------------------
    if snap.begin_snap is not None and snap.end_snap is not None:
        gap = snap.end_snap - snap.begin_snap
        if gap <= 0:
            verdict.add("INVALID", f"End snapshot ({snap.end_snap}) is not after begin snapshot ({snap.begin_snap}).")
        elif gap > 1 and elapsed is not None and elapsed > MAX_ELAPSED_MINUTES:
            verdict.add(
                "QUESTIONABLE",
                f"Report spans {gap} snapshot intervals; a missing or merged snapshot would "
                "distort the deltas.",
            )

    # --- idle window --------------------------------------------------------
    aas = report.average_active_sessions
    if aas is not None and aas < IDLE_AAS_THRESHOLD:
        verdict.add(
            "INVALID",
            f"Average Active Sessions is {aas:.2f} — the instance was effectively idle "
            "during this window. Tuning conclusions cannot be drawn from it.",
        )
    if report.snapshot.db_time_minutes == 0:
        verdict.add("INVALID", "DB Time is zero for this window.")

    # --- RAC ---------------------------------------------------------------
    if rac_problem and report.instance.rac and report.report_kind != "awr-global":
        verdict.add(
            "QUESTIONABLE",
            "Single-instance AWR supplied for a cluster-wide problem; request the global "
            "report (awrgrpt.sql) to see instance skew and interconnect waits.",
        )
    if report.instance.rac and report.report_kind == "awr":
        verdict.add(
            "QUESTIONABLE",
            "Database is RAC but this is a single-instance report — findings apply to "
            f"instance {report.instance.instance_name or '?'} only.",
        )

    # --- problem-window overlap --------------------------------------------
    if problem_window:
        begin = parse_timestamp(snap.begin_time)
        end = parse_timestamp(snap.end_time)
        if begin and end:
            p_start, p_end = problem_window
            if end <= p_start or begin >= p_end:
                verdict.add(
                    "INVALID",
                    f"Report period {begin:%Y-%m-%d %H:%M}–{end:%H:%M} does not overlap the "
                    f"reported problem window {p_start:%Y-%m-%d %H:%M}–{p_end:%H:%M}.",
                )
            elif begin > p_start or end < p_end:
                verdict.add(
                    "QUESTIONABLE",
                    "Report period only partially covers the reported problem window.",
                )
        else:
            verdict.add(
                "QUESTIONABLE",
                "Snapshot timestamps could not be parsed, so overlap with the problem "
                "window could not be verified.",
            )

    # --- structural completeness -------------------------------------------
    if report.parse_warnings:
        for warning in report.parse_warnings:
            verdict.add("QUESTIONABLE", warning)
    critical_missing = [
        section
        for section in ("Load Profile", "Top Foreground Events", "SQL ordered by Elapsed Time")
        if section in report.sections_missing
    ]
    if critical_missing:
        verdict.add(
            "QUESTIONABLE",
            "Report is missing sections required for full analysis: " + ", ".join(critical_missing),
        )
    if "Snapshot Information" in report.sections_missing:
        verdict.add("INVALID", "Snapshot header not found — the file is not a complete AWR report.")

    return verdict


REFUSAL_TEXT = (
    "AWR window is not representative. Requires a targeted snapshot/ASH window."
)


def refusal_message(verdict: ValidityVerdict) -> str:
    reasons = "\n".join(f"  - {reason}" for reason in verdict.reasons)
    return f"{REFUSAL_TEXT}\n\nReasons:\n{reasons}"


def looks_like_awr(raw: str) -> bool:
    """Cheap pre-flight used by the CLI to reject obviously wrong input."""
    return bool(re.search(r"workload repository|statspack|ASH Report|ADDM Report", raw[:20000], re.IGNORECASE))
