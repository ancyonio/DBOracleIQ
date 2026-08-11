"""Analysis-rule tests: DB Time ranking, wait interpretation, ratio rejection.

Covers Sections 17.4, 17.5, 17.6 and the Section 35 critical failure
conditions that relate to them.
"""

from __future__ import annotations

import pytest

from oracle_diag import ratios, waits
from oracle_diag.awr_parser import parse_awr
from oracle_diag.dbtime import (
    classify_sql_problem,
    idle_events_excluded,
    profile_workload,
    rank_foreground_events,
    rank_top_sql,
)
from oracle_diag.findings import build_findings
from oracle_diag.model import Finding
from oracle_diag.ratios import RatioTuningViolation

from conftest import FIXTURES


@pytest.fixture(scope="module")
def report():
    return parse_awr(FIXTURES / "awr_19c_billing.html")


@pytest.fixture(scope="module")
def profile(report):
    return profile_workload(report)


@pytest.fixture(scope="module")
def findings(report, profile):
    return build_findings(report, profile)


# --- 17.4 DB Time ranking --------------------------------------------------

def test_idle_events_are_excluded_from_ranking(report):
    ranked = [e.event for e in rank_foreground_events(report)]
    assert "SQL*Net message from client" not in ranked
    assert "SQL*Net message from client" in idle_events_excluded(report)


def test_events_ranked_by_pct_db_time(report):
    ranked = rank_foreground_events(report)
    percentages = [e.pct_db_time for e in ranked]
    assert percentages == sorted(percentages, reverse=True)
    assert ranked[0].event == "log file sync"


def test_workload_classified_as_wait_bound(profile):
    assert profile.classification == "WAIT-BOUND"
    assert profile.db_cpu_pct == pytest.approx(22.0)


def test_aas_compared_against_cores(profile):
    assert profile.cpu_saturation == "HEADROOM"
    assert profile.average_active_sessions == pytest.approx(3.575, rel=1e-3)


def test_immaterial_event_produces_no_finding(findings):
    # "latch: shared pool" is 1.0% of DB Time — below the materiality threshold.
    assert not any("latch: shared pool" in f.title for f in findings)


# --- 17.5 wait interpretation ---------------------------------------------

def test_sequential_read_is_not_read_as_indexes_are_good():
    text = waits.interpret("db file sequential read").lower()
    assert "single-block" in text
    assert "not" in text          # explicitly rejects the "indexing is healthy" reading


def test_scattered_read_is_not_read_as_add_an_index():
    text = waits.interpret("db file scattered read").lower()
    assert "multi-block" in text
    assert "not automatically wrong" in text


def test_idle_events_flagged():
    assert waits.is_idle("SQL*Net message from client")
    assert waits.is_idle("anything", wait_class="Idle")
    assert not waits.is_idle("log file sync")


def test_log_file_sync_maps_to_a_code_level_cause():
    cause = waits.code_cause("log file sync").lower()
    assert "commit" in cause and "loop" in cause


def test_unknown_event_is_reported_as_unknown():
    assert "unknown" in waits.interpret("zzz: made up event").lower()


# --- 17.6 ratio-based tuning ----------------------------------------------

def test_ratios_are_parsed_but_never_produce_a_finding(report, findings):
    assert report.efficiency_ratios["buffer hit %"].value == pytest.approx(87.62)
    for finding in findings:
        assert "buffer hit" not in finding.metric.lower()
        assert finding.awr_section.lower() != "instance efficiency percentages"


def test_low_soft_parse_is_offered_only_as_corroboration(report):
    notes = " ".join(ratios.corroborating_notes(report)).lower()
    assert "soft parse" in notes
    assert "corroborating only" in notes


def test_ratio_based_recommendation_is_rejected():
    """Regression test for the documented anti-pattern."""
    bad = Finding(
        title="Increase the buffer cache",
        awr_section="Instance Efficiency Percentages",
        metric="Buffer Hit % is 87.62",
        root_cause="Buffer Hit % below 90%",
        recommendation="Increase db_cache_size",
    )
    with pytest.raises(RatioTuningViolation):
        ratios.assert_no_ratio_recommendation([bad])


def test_ratio_finding_survives_when_backed_by_time_evidence():
    ok = Finding(
        title="Parsing consumes DB Time",
        awr_section="Time Model Statistics; SQL ordered by Parse Calls",
        metric="hard parse elapsed time = 6.3% of DB Time",
        root_cause="Literal SQL. Corroborating: Soft Parse % = 85.1",
    )
    ratios.assert_no_ratio_recommendation([ok])   # must not raise


# --- 17.7 per-execution normalisation -------------------------------------

def test_execution_count_problem_is_distinguished_from_plan_problem(report):
    rows = {r.sql_id: r for r in rank_top_sql(report)}
    assert classify_sql_problem(rows["3m6xnnx7z3wz5"]).startswith("EXECUTION-COUNT")
    assert classify_sql_problem(rows["28x8hacg9n8jw"]).startswith("PER-EXECUTION")


def test_execution_count_problem_gets_the_opposite_recommendation(findings):
    finding = next(f for f in findings if "3m6xnnx7z3wz5" in f.title)
    assert "reduce how often it is called" in finding.recommendation.lower()
    plan_finding = next(f for f in findings if "28x8hacg9n8jw" in f.title)
    assert "plan/access-path" in plan_finding.recommendation.lower()


# --- findings contract -----------------------------------------------------

def test_commit_in_loop_finding_is_evidence_backed(findings):
    finding = next(f for f in findings if "Commit latency" in f.title)
    assert "user commits = 486,190" in finding.metric
    assert "FORALL" in finding.recommendation
    assert "log file sync" in finding.validation or "log file sync" in finding.metric
    # Average log file sync in this fixture is 10.92 ms, which does not by
    # itself separate "too many commits" from "slow LGWR writes", so the
    # finding must stay MEDIUM and say what would resolve the ambiguity.
    assert finding.confidence == "MEDIUM"
    assert "log file parallel write" in finding.root_cause


def test_commit_finding_is_high_confidence_when_latency_is_low(report, profile):
    """Cheap-but-frequent commits are unambiguous: the fix is commit frequency."""
    sync = next(e for e in report.foreground_events if e.event == "log file sync")
    original = sync.avg_wait_ms
    sync.avg_wait_ms = 1.2
    try:
        finding = next(f for f in build_findings(report, profile) if "Commit latency" in f.title)
        assert finding.confidence == "HIGH"
        assert "row-by-row loop" in finding.root_cause
    finally:
        sync.avg_wait_ms = original


def test_parameter_change_finding_requires_human_approval(findings):
    finding = next(f for f in findings if "Initialization parameters changed" in f.title)
    assert finding.requires_human_approval is True
    assert finding.risk == "HIGH"


def test_flat_advisory_curve_rejects_more_memory(findings):
    finding = next(f for f in findings if "advisory curve is flat" in f.title)
    assert "Do not resize" in finding.recommendation
    assert finding.requires_human_approval is False


def test_every_finding_carries_the_full_contract(findings):
    for finding in findings:
        assert finding.awr_section
        assert finding.metric
        assert finding.root_cause
        assert finding.recommendation
        assert finding.risk in ("LOW", "MEDIUM", "HIGH")
        assert finding.confidence in ("LOW", "MEDIUM", "HIGH")
        assert finding.evidence_class in ("OBSERVED", "INFERRED", "RECOMMENDED", "VALIDATED", "UNKNOWN")
        assert finding.validation


def test_db_cpu_is_not_labelled_a_wait_event(findings):
    cpu = [f for f in findings if "DB CPU" in f.metric]
    assert cpu, "DB CPU should still be reported"
    assert all("Wait event" not in f.title for f in cpu)
