"""Parser unit tests — Section 17.17.

These assert *extracted numeric values per section*. If a future parser change
silently starts model-guessing or dropping a section, these fail.
"""

from __future__ import annotations

import pytest

from oracle_diag.awr_parser import NotAnAwrReport, detect_report, parse_awr, parse_awr_string

from conftest import FIXTURES


@pytest.fixture(scope="module")
def html_report():
    return parse_awr(FIXTURES / "awr_19c_billing.html")


@pytest.fixture(scope="module")
def text_report():
    return parse_awr(FIXTURES / "awr_19c_billing.txt")


# --- detection -------------------------------------------------------------

def test_detects_html_awr(html_report):
    assert html_report.report_kind == "awr"
    assert html_report.source_format == "html"


def test_detects_text_awr(text_report):
    assert text_report.report_kind == "awr"
    assert text_report.source_format == "text"


def test_rejects_non_awr_file():
    raw = (FIXTURES / "not_an_awr.html").read_text(encoding="utf-8")
    with pytest.raises(NotAnAwrReport):
        parse_awr_string(raw, source_path="not_an_awr.html")


def test_detect_report_kinds():
    assert detect_report("WORKLOAD REPOSITORY Compare Periods Report")[0] == "awr-diff"
    assert detect_report("ASH Report For BILLPRD")[0] == "ash"
    assert detect_report("STATSPACK report for")[0] == "statspack"
    assert detect_report("hello world")[0] == "unknown"


# --- header / snapshot -----------------------------------------------------

def test_instance_header_values(html_report):
    assert html_report.instance.db_name == "BILLPRD"
    assert html_report.instance.instance_name == "billprd1"
    assert html_report.instance.release == "19.0.0.0.0"
    assert html_report.instance.rac is False
    assert html_report.instance.cores == 8
    assert html_report.instance.cpus == 16


def test_snapshot_values(html_report):
    snap = html_report.snapshot
    assert snap.begin_snap == 48120
    assert snap.end_snap == 48121
    assert snap.elapsed_minutes == pytest.approx(60.05)
    assert snap.db_time_minutes == pytest.approx(214.71)
    assert snap.restart_detected is False


def test_average_active_sessions_is_derived_not_guessed(html_report):
    # AAS = DB Time / Elapsed, both parsed from the header.
    assert html_report.average_active_sessions == pytest.approx(214.71 / 60.05, rel=1e-6)


# --- sections --------------------------------------------------------------

def test_load_profile_numbers(html_report):
    assert html_report.load_profile["db time(s):"].value == pytest.approx(3.6)
    assert html_report.load_profile["logical read (blocks):"].value == pytest.approx(412880.5)
    assert html_report.load_profile["executes (sql):"].value == pytest.approx(2940.7)


def test_time_model_numbers(html_report):
    assert html_report.time_model["db cpu"].value == pytest.approx(2834.21)
    assert html_report.time_model["hard parse elapsed time %"].value == pytest.approx(6.31)


def test_foreground_events_parsed_with_units(html_report):
    events = {e.event: e for e in html_report.foreground_events}
    sync = events["log file sync"]
    assert sync.waits == pytest.approx(486190)
    assert sync.total_wait_seconds == pytest.approx(5307.6)
    assert sync.pct_db_time == pytest.approx(41.2)
    assert sync.avg_wait_ms == pytest.approx(10.92)   # "10.92ms" -> ms
    assert sync.wait_class == "Commit"


def test_top_sql_merged_across_sections(html_report):
    row = html_report.top_sql["3m6xnnx7z3wz5"]
    assert row.elapsed_seconds == pytest.approx(3452.10)
    assert row.executions == pytest.approx(486204)
    assert row.elapsed_per_exec == pytest.approx(0.0071)
    assert row.pct_db_time == pytest.approx(26.80)
    assert row.buffer_gets == pytest.approx(102884220)   # from "SQL ordered by Gets"
    assert row.plan_hash_value == "2841159993"
    assert row.gets_per_exec == pytest.approx(102884220 / 486204)


def test_complete_sql_text_captured(html_report):
    text = html_report.sql_text["3m6xnnx7z3wz5"]
    assert "UPDATE billing_charges" in text


def test_instance_activity(html_report):
    assert html_report.instance_activity["user commits"].value == pytest.approx(486190)


def test_segments_parsed(html_report):
    rows = {(s.segment, s.statistic): s for s in html_report.segments}
    lock = rows[("BILLING_CHARGES", "Row Lock Waits")]
    assert lock.value == pytest.approx(38204)
    assert lock.pct == pytest.approx(62.40)


def test_advisory_curve_parsed(html_report):
    pga = html_report.advisories["PGA"]
    assert len(pga) == 4
    assert pga[0].size_factor == pytest.approx(0.50)
    assert pga[-1].estimate == pytest.approx(12790)


def test_changed_parameters_detected(html_report):
    assert "optimizer_index_cost_adj" in html_report.changed_parameters
    assert html_report.changed_parameters["optimizer_index_cost_adj"] == "100 -> 10"


def test_every_metric_records_its_section(html_report):
    for metric in list(html_report.load_profile.values()) + list(html_report.time_model.values()):
        assert metric.section, "a parsed metric must cite the AWR section it came from"


# --- text format parity ----------------------------------------------------

def test_text_report_matches_html_on_shared_metrics(text_report, html_report):
    assert text_report.snapshot.db_time_minutes == html_report.snapshot.db_time_minutes
    assert text_report.top_sql["3m6xnnx7z3wz5"].executions == pytest.approx(486204)
    assert text_report.time_model["db cpu"].value == pytest.approx(2834.21)
    events = {e.event: e.pct_db_time for e in text_report.foreground_events}
    assert events["log file sync"] == pytest.approx(41.2)


def test_text_report_sql_text_block(text_report):
    assert "UPDATE billing_charges" in text_report.sql_text["3m6xnnx7z3wz5"]


# --- degraded input --------------------------------------------------------

def test_truncated_report_is_parsed_but_flagged():
    report = parse_awr(FIXTURES / "awr_truncated.html")
    assert report.snapshot.begin_snap == 48120          # earlier sections survive
    assert report.parse_warnings, "truncation must be reported, not swallowed"
    assert "SQL ordered by Gets" in report.sections_missing


def test_missing_sections_are_listed_not_invented(html_report):
    assert "SQL ordered by Reads" in html_report.sections_missing
    assert "SQL ordered by User I/O Wait Time" in html_report.sections_missing
