"""Negative tests for the report validity gate — Section 17.3 / 17.17.

Each of these is a window that must NOT produce recommendations.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from oracle_diag.awr_parser import parse_awr
from oracle_diag.dbtime import profile_workload
from oracle_diag.findings import build_findings, not_determinable
from oracle_diag.report import render_markdown
from oracle_diag.validity import check_validity, refusal_message

from conftest import FIXTURES


def test_valid_window_passes():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    assert check_validity(report).status == "VALID"


def test_instance_restart_invalidates_the_report():
    report = parse_awr(FIXTURES / "awr_restart.html")
    verdict = check_validity(report)
    assert verdict.status == "INVALID"
    assert any("restart" in r.lower() for r in verdict.reasons)


def test_idle_and_overlong_window_invalidates_the_report():
    report = parse_awr(FIXTURES / "awr_idle_24h.html")
    verdict = check_validity(report)
    assert verdict.status == "INVALID"
    joined = " ".join(verdict.reasons).lower()
    assert "1440 minutes" in joined
    assert "idle" in joined


def test_non_overlapping_problem_window_invalidates_the_report():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    verdict = check_validity(
        report,
        problem_window=(datetime(2026, 8, 10, 14, 0), datetime(2026, 8, 10, 15, 0)),
    )
    assert verdict.status == "INVALID"
    assert any("does not overlap" in r for r in verdict.reasons)


def test_partial_overlap_is_questionable_not_invalid():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    verdict = check_validity(
        report,
        problem_window=(datetime(2026, 8, 10, 9, 30), datetime(2026, 8, 10, 10, 30)),
    )
    assert verdict.status == "QUESTIONABLE"
    assert verdict.analyzable


def test_invalid_window_produces_a_refusal_not_recommendations():
    """The documented correct output for an unrepresentative window."""
    report = parse_awr(FIXTURES / "awr_idle_24h.html")
    verdict = check_validity(report)
    profile = profile_workload(report)

    markdown = render_markdown(report, verdict, profile, [], None, not_determinable(report, None))

    assert "AWR window is not representative" in markdown
    assert "Analysis Refused" in markdown
    # No finding sections may be rendered for a refused report.
    assert "## Code-Correlated Findings" not in markdown
    assert "Not Determinable From This AWR" in markdown


def test_refusal_message_lists_reasons():
    report = parse_awr(FIXTURES / "awr_restart.html")
    message = refusal_message(check_validity(report))
    assert message.startswith("AWR window is not representative.")
    assert "Reasons:" in message
