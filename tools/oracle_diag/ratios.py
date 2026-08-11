"""Ratio-based tuning guard — Section 17.6.

The Instance Efficiency Percentages block is the most misused part of AWR.
"Buffer Hit % is 87%, increase the buffer cache" is a *critical failure
condition* for this solution (Section 35), so the rule is enforced in code
rather than left to prompt discipline:

* Ratios are parsed (so they can be shown) but are marked ``corroborating``.
* :func:`assert_no_ratio_recommendation` rejects any finding whose evidence
  rests on a ratio alone. The test suite asserts this holds.
"""

from __future__ import annotations

import re
from typing import Iterable, List

from .model import AwrReport, Finding

#: Metrics that may never stand alone as evidence for a recommendation.
QUARANTINED_RATIOS = (
    "buffer nowait %",
    "buffer hit %",
    "library hit %",
    "redo nowait %",
    "in-memory sort %",
    "soft parse %",
    "latch hit %",
    "% non-parse cpu",
    "execute to parse %",
    "parse cpu to parse elapsd %",
    "flash cache hit %",
)

_RATIO_TOKENS = re.compile(
    r"buffer\s+hit|library\s+hit|soft\s+parse\s*%|latch\s+hit|buffer\s+nowait|"
    r"redo\s+nowait|in-?memory\s+sort|execute\s+to\s+parse|non-?parse\s+cpu",
    re.IGNORECASE,
)

_TIME_TOKENS = re.compile(
    r"db\s*time|elapsed|wait\s+time|%\s*of\s*db\s*time|db\s*cpu|per\s+exec|"
    r"buffer\s+gets|logical\s+reads|physical\s+reads|user\s+commits|executions|"
    r"time\s+model|ash|sql_?id|plan\s+hash",
    re.IGNORECASE,
)


class RatioTuningViolation(AssertionError):
    """Raised when a finding would be justified by a ratio alone."""


def is_quarantined(metric_name: str) -> bool:
    name = metric_name.strip().lower()
    return any(name.startswith(ratio.rstrip("%").strip()) or name == ratio for ratio in QUARANTINED_RATIOS)


def corroborating_notes(report: AwrReport) -> List[str]:
    """Ratios rendered as *hints*, explicitly labelled as non-evidence.

    A low Soft Parse % may corroborate a bind-variable finding that is already
    visible in "SQL ordered by Parse Calls" and library-cache waits — it may
    never be the reason for a recommendation on its own.
    """
    notes: List[str] = []
    for key, metric in report.efficiency_ratios.items():
        if metric.value is None:
            continue
        if "soft parse" in key and metric.value < 90:
            notes.append(
                f"Soft Parse % = {metric.value:.1f} (corroborating only — confirm against "
                "SQL ordered by Parse Calls, hard parse elapsed time and library cache waits)."
            )
        elif "execute to parse" in key and metric.value < 50:
            notes.append(
                f"Execute to Parse % = {metric.value:.1f} (corroborating only — indicates cursors "
                "are re-parsed rather than held open; confirm in Parse Calls and Time Model)."
            )
    return notes


def evidence_mentions_time(text: str) -> bool:
    return bool(_TIME_TOKENS.search(text or ""))


def evidence_mentions_ratio(text: str) -> bool:
    return bool(_RATIO_TOKENS.search(text or ""))


def assert_no_ratio_recommendation(findings: Iterable[Finding]) -> None:
    """Fail loudly if any finding rests on a ratio without time-based evidence."""
    for finding in findings:
        blob = " ".join(
            [finding.metric or "", finding.awr_section or "", finding.root_cause or "", finding.title or ""]
        )
        if evidence_mentions_ratio(blob) and not evidence_mentions_time(blob):
            raise RatioTuningViolation(
                "Ratio-based tuning detected — finding "
                f"{finding.title!r} is justified by a ratio with no DB Time / per-execution "
                "evidence. See Section 17.6."
            )
        if finding.awr_section.strip().lower() == "instance efficiency percentages":
            raise RatioTuningViolation(
                f"Finding {finding.title!r} cites Instance Efficiency Percentages as its "
                "evidence section. Ratios are corroborating hints only."
            )
