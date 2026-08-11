"""Output-contract and golden-output tests — Sections 17.16, 33, 17.13, 17.11."""

from __future__ import annotations

import json

import pytest

from oracle_diag.ash_parser import parse_ash, summarize
from oracle_diag.awr_parser import parse_awr
from oracle_diag.cli import main
from oracle_diag.compare import compare, comparison_findings
from oracle_diag.correlate import build_repo_index, correlate
from oracle_diag.dbtime import profile_workload
from oracle_diag.findings import build_findings, not_determinable
from oracle_diag.redact import redact_report
from oracle_diag.report import (
    LICENSING_NOTE,
    render_comparison_markdown,
    render_json,
    render_markdown,
)
from oracle_diag.validity import check_validity

from conftest import FIXTURES, REPO_FIXTURE


@pytest.fixture(scope="module")
def analysis():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    verdict = check_validity(report)
    redact_report(report)
    profile = profile_workload(report)
    correlation = correlate(report, build_repo_index(REPO_FIXTURE))
    findings = build_findings(report, profile, correlation)
    return report, verdict, profile, findings, correlation


@pytest.fixture(scope="module")
def markdown(analysis):
    report, verdict, profile, findings, correlation = analysis
    return render_markdown(
        report, verdict, profile, findings, correlation, not_determinable(report, correlation)
    )


# --- 17.16 output contract -------------------------------------------------

REQUIRED_SECTIONS = [
    "## Report Context",
    "Window Validity:",
    "Average Active Sessions",
    "## Workload Profile",
    "## Top Bottlenecks (ranked by % of DB Time)",
    "## Top SQL (total and per execution)",
    "## Code-Correlated Findings",
    "### Unmatched SQL (reported, not omitted)",
    "## Not Determinable From This AWR",
    "## Required Next Evidence",
]


@pytest.mark.parametrize("section", REQUIRED_SECTIONS)
def test_output_contract_section_present(markdown, section):
    assert section in markdown


def test_not_determinable_section_is_never_empty(markdown):
    body = markdown.split("## Not Determinable From This AWR", 1)[1]
    assert "(none recorded" not in body


def test_licensing_note_always_stated(markdown):
    assert LICENSING_NOTE in markdown
    assert "Diagnostics Pack" in markdown
    assert "Statspack" in markdown


def test_cpu_bound_vs_wait_bound_is_stated(markdown):
    assert "Classification: WAIT-BOUND" in markdown


def test_idle_exclusion_is_disclosed(markdown):
    assert "Idle events excluded from ranking" in markdown


def test_human_approval_is_flagged_for_high_risk(markdown):
    assert "HUMAN APPROVAL REQUIRED" in markdown


# --- 33 hallucination control ---------------------------------------------

def test_every_number_in_the_report_traces_to_a_parsed_metric(analysis, markdown):
    """Spot-check: headline values in the rendering equal the parsed values."""
    report = analysis[0]
    assert f"{report.snapshot.db_time_minutes:.1f} min" in markdown
    assert f"{report.average_active_sessions:.2f}" in markdown
    sync = next(e for e in report.foreground_events if e.event == "log file sync")
    assert f"{sync.pct_db_time:.1f}" in markdown


def test_absent_metric_is_reported_as_absent():
    report = parse_awr(FIXTURES / "awr_truncated.html")
    verdict = check_validity(report)
    profile = profile_workload(report)
    markdown = render_markdown(report, verdict, profile, [], None, not_determinable(report, None))
    assert "not present in the supplied AWR report" in markdown


def test_json_payload_is_machine_checkable(analysis):
    report, verdict, profile, findings, correlation = analysis
    payload = json.loads(
        render_json(report, verdict, profile, findings, correlation, not_determinable(report, correlation))
    )
    assert payload["validity"]["status"] == "VALID"
    assert payload["licensing_note"]
    assert payload["not_determinable"]
    assert payload["correlation"]["matched"][0]["confidence"] == "HIGH"
    for finding in payload["findings"]:
        assert finding["awr_section"]
        assert finding["validation"]


# --- 17.13 comparison ------------------------------------------------------

def test_comparison_separates_regression_from_workload_growth():
    baseline = parse_awr(FIXTURES / "awr_19c_billing.html")
    current = parse_awr(FIXTURES / "awr_billing_after.html")
    result = compare(baseline, current)

    assert "performance regression" in result.headline
    verdicts = {d.sql_id: d.verdict for d in result.sql_deltas}
    assert verdicts["9uxbtqnvv1rfz"] == "REGRESSED"
    assert verdicts["3m6xnnx7z3wz5"] == "IMPROVED"

    regression = next(d for d in result.sql_deltas if d.sql_id == "9uxbtqnvv1rfz")
    assert regression.plan_changed is True


def test_comparison_findings_route_to_spm_and_require_approval():
    baseline = parse_awr(FIXTURES / "awr_19c_billing.html")
    current = parse_awr(FIXTURES / "awr_billing_after.html")
    result = compare(baseline, current)
    findings = comparison_findings(result)

    finding = next(f for f in findings if "9uxbtqnvv1rfz" in f.title)
    assert "DBMS_SPM" in finding.recommendation
    assert finding.requires_human_approval is True

    markdown = render_comparison_markdown(result, findings)
    assert "normalised before any regression claim" in markdown
    assert "optimizer_index_cost_adj" in markdown


# --- 17.11 ASH -------------------------------------------------------------

def test_ash_summary_resolves_spike_and_blocking():
    report = parse_ash(FIXTURES / "ashrpt_billing.html")
    text = summarize(report)

    assert report.begin_time == "10-Aug-26 09:20:00"
    assert report.sample_count == 4204
    assert "Blocking chains" in text
    assert "3m6xnnx7z3wz5" in text
    assert "Activity is concentrated" in " ".join(report.notes)
    assert "ASH is a sample" in text
    assert "SQL*Net message from client" not in text   # idle excluded


# --- CLI -------------------------------------------------------------------

def test_cli_analyze_exit_codes(tmp_path, capsys):
    out = tmp_path / "report.md"
    code = main(
        ["analyze", str(FIXTURES / "awr_19c_billing.html"), "--repo", str(REPO_FIXTURE),
         "--out", str(out)]
    )
    assert code == 0
    assert "Not Determinable From This AWR" in out.read_text(encoding="utf-8")


def test_cli_returns_nonzero_for_unrepresentative_window(tmp_path):
    out = tmp_path / "idle.md"
    code = main(["analyze", str(FIXTURES / "awr_idle_24h.html"), "--out", str(out)])
    assert code == 2
    assert "not representative" in out.read_text(encoding="utf-8")


def test_cli_rejects_a_non_awr_file(capsys):
    code = main(["analyze", str(FIXTURES / "not_an_awr.html")])
    assert code == 3
    assert "not a recognisable" in capsys.readouterr().err


def test_cli_sqlid_matches_oracle(capsys):
    assert main(["sqlid", "select * from dual"]) == 0
    assert capsys.readouterr().out.strip() == "a5ks9fhw2v9s1"
