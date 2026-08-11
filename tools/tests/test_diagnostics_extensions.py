"""Tests for the diagnostics capabilities added to close the review gaps:
ADDM ingestion (P1-3), RAC depth (P1-4), execution-plan parsing (P2-4),
version-drift tolerance and the conformance harness (P0-2)."""

from __future__ import annotations

import json

import pytest

from oracle_diag.addm_parser import (
    NotAnAddmReport,
    compare_with_findings,
    parse_addm,
    parse_addm_string,
)
from oracle_diag.addm_parser import summarize as summarize_addm
from oracle_diag.awr_parser import parse_awr
from oracle_diag.conformance import (
    build_manifest,
    check_expectations,
    expectation_template,
    render_manifest,
)
from oracle_diag.dbtime import profile_workload
from oracle_diag.findings import build_findings
from oracle_diag.xplan_parser import (
    EstimatesOnlyPlan,
    NotAnExecutionPlan,
    heaviest_lines,
    parse_plan,
    parse_plan_string,
    worst_misestimates,
)
from oracle_diag.xplan_parser import summarize as summarize_plan

from conftest import FIXTURES


# ---------------------------------------------------------------------------
# Version drift (P0-2 risk reduction)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def drift():
    return parse_awr(FIXTURES / "awr_12c_drift.html")


def test_drift_report_header(drift):
    assert drift.instance.release == "12.1.0.2.0"
    assert drift.snapshot.db_time_minutes == pytest.approx(140.25)


def test_time_s_column_wording_is_parsed(drift):
    """12c calls it 'Time(s)'; 19c calls it 'Total Wait Time (sec)'."""
    event = next(e for e in drift.foreground_events if e.event == "db file sequential read")
    assert event.total_wait_seconds == pytest.approx(4102.5)


def test_pct_total_call_time_wording_is_parsed(drift):
    """11g/12c label % of DB Time as '% Total Call Time'."""
    event = next(e for e in drift.foreground_events if e.event == "db file sequential read")
    assert event.pct_db_time == pytest.approx(48.8)


def test_label_value_pair_efficiency_layout(drift):
    """The 12c efficiency table has no <th> at all — pairs across each row."""
    assert drift.efficiency_ratios["buffer hit %"].value == pytest.approx(94.20)
    assert drift.efficiency_ratios["soft parse %"].value == pytest.approx(98.80)
    assert "99.98" not in drift.efficiency_ratios      # the old mis-parse


def test_elap_per_exec_wording_is_read_not_derived(drift):
    """12c writes 'Elap per Exec (s)'. Reporting a derived value while claiming
    it was parsed is the exact failure this project exists to prevent."""
    row = drift.top_sql["7bxc9fqp1lm2v"]
    assert row.elapsed_per_exec == pytest.approx(4.99)   # reported, not 4204.10/842


# ---------------------------------------------------------------------------
# Conformance harness (P0-2)
# ---------------------------------------------------------------------------

def test_manifest_exposes_parsed_values_with_raw_cells():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    manifest = build_manifest(report)
    assert manifest["headline"]["DB Time"]["value"] == pytest.approx(214.71)
    load = manifest["load_profile"]["DB Time(s):"]
    assert load["parsed"] == pytest.approx(3.6)
    assert load["raw_cell"] == "3.6"      # provenance, so a human can check it


def test_manifest_renders_a_checkable_document():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    text = render_manifest(build_manifest(report))
    assert "Parser Conformance Manifest" in text
    assert "raw cell it came from" in text
    assert "Section detection" in text


def test_expectations_pass_against_their_own_report():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    expected = expectation_template(report)
    assert check_expectations(report, expected).ok


def test_expectations_detect_drift():
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    expected = expectation_template(report)
    expected["headline"]["DB Time"] = 999.0
    result = check_expectations(report, expected)
    assert not result.ok
    assert any("DB Time" in m for m in result.mismatches)


def test_expectation_template_is_small_enough_to_hand_check():
    """An expectation file nobody checks proves nothing."""
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    template = expectation_template(report)
    values = (
        len(template["headline"])
        + len(template["foreground_event_pct_db_time"])
        + len(template["top_sql_elapsed_per_exec"])
    )
    assert values <= 40


# ---------------------------------------------------------------------------
# RAC (P1-4)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def rac():
    return parse_awr(FIXTURES / "awrgrpt_rac.html")


def test_global_report_detected(rac):
    assert rac.report_kind == "awr-global"
    assert rac.instance.rac is True
    assert rac.instance.is_global_report is True


def test_global_cache_metrics_parsed(rac):
    assert rac.global_cache["global cache blocks received"].value == pytest.approx(18204.10)
    assert rac.global_cache["buffer access - remote cache %"].value == pytest.approx(34.10)
    assert rac.global_cache["avg global cache cr block receive time (ms)"].value == pytest.approx(8.44)


def test_per_instance_rows_parsed(rac):
    assert len(rac.rac_instances) == 2
    assert rac.rac_instances[0]["Instance"] == "tradeprd1"


@pytest.fixture(scope="module")
def rac_findings(rac):
    return build_findings(rac, profile_workload(rac))


def test_slow_interconnect_is_a_high_risk_finding(rac_findings):
    finding = next(f for f in rac_findings if "Cache-fusion" in f.title)
    assert finding.risk == "HIGH"
    assert finding.requires_human_approval is True
    assert "not a SQL problem" in finding.root_cause


def test_remote_cache_access_finding(rac_findings):
    finding = next(f for f in rac_findings if "remote instance" in f.title)
    assert "service" in finding.recommendation.lower()


def test_instance_skew_detected(rac_findings):
    finding = next(f for f in rac_findings if "skewed" in f.title)
    assert "tradeprd1" in finding.title
    assert "not a code change" in finding.recommendation


def test_gc_events_are_not_treated_as_idle(rac):
    from oracle_diag.dbtime import rank_foreground_events
    ranked = [e.event for e in rank_foreground_events(rac)]
    assert "gc buffer busy acquire" in ranked
    assert "SQL*Net message from client" not in ranked


# ---------------------------------------------------------------------------
# ADDM (P1-3)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def addm():
    return parse_addm(FIXTURES / "addmrpt_billing.txt")


def test_addm_findings_with_impact(addm):
    assert len(addm.findings) == 3
    top = addm.ranked[0]
    assert top.impact_pct == pytest.approx(41.2)
    assert top.impact_seconds == pytest.approx(5308)
    assert "log file sync" in top.title


def test_addm_sql_ids_extracted(addm):
    finding = next(f for f in addm.findings if f.number == 2)
    assert "3m6xnnx7z3wz5" in finding.sql_ids


def test_tuning_pack_requirement_flagged(addm):
    finding = next(f for f in addm.findings if f.number == 2)
    assert finding.requires_tuning_pack is True
    assert any("Tuning Pack" in n for n in addm.notes)


def test_delegating_advice_is_called_out(addm):
    assert any("Repeating that verbatim is not analysis" in n for n in addm.notes)


def test_agreement_is_decided_on_shared_subjects(addm):
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    findings = build_findings(report, profile_workload(report))
    comparison = compare_with_findings(addm, findings)

    agreed = " ".join(comparison.agreed)
    assert "log file sync" in agreed          # both found the commit problem
    assert "3m6xnnx7z3wz5" in agreed          # both found the top SQL

    # ADDM wants a bigger buffer cache; our advisory-curve analysis says the
    # curve is flat. That disagreement is the whole point of ingesting ADDM.
    assert any("buffer cache" in item.lower() for item in comparison.addm_only)


def test_addm_summary_states_agreement_explicitly(addm):
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    comparison = compare_with_findings(addm, build_findings(report, profile_workload(report)))
    text = summarize_addm(addm, comparison)
    assert "Agreement with the DB Time ranking" in text
    assert "silently repeating ADDM is not analysis" in text


def test_non_addm_input_rejected():
    with pytest.raises(NotAnAddmReport):
        parse_addm_string("This is a quarterly sales summary.")


# ---------------------------------------------------------------------------
# Execution plan (P2-4)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def plan():
    return parse_plan(FIXTURES / "xplan_allstats.txt")


def test_plan_header(plan):
    assert plan.sql_id == "9uxbtqnvv1rfz"
    assert plan.plan_hash_value == "884120397"
    assert plan.child_number == 0
    assert plan.has_actuals is True


def test_plan_lines_and_units(plan):
    assert len(plan.lines) == 8
    root = plan.lines[0]
    assert root.a_rows == pytest.approx(1204)
    assert root.buffers == pytest.approx(1_598_000)      # "1598K"
    assert root.a_time_seconds == pytest.approx(7.94)


def test_misestimate_is_normalised_per_start(plan):
    """E-Rows is per start. A naive comparison would report line 6 as 1204x wrong."""
    line6 = next(l for l in plan.lines if l.id == 6)
    assert line6.starts == 1204
    assert line6.misestimate_factor == pytest.approx(1.0)


def test_worst_misestimate_is_the_deepest_one(plan):
    worst = worst_misestimates(plan)
    assert worst[0].id == 5                       # the index range scan
    assert worst[0].misestimate_factor > 200
    assert worst[0].misestimate_direction == "under"


def test_self_buffers_exclude_children(plan):
    """Buffers is cumulative; the expensive line is found by self cost."""
    heaviest = heaviest_lines(plan)[0]
    assert heaviest.id == 7
    assert heaviest.self_buffers == pytest.approx(1_186_000)
    root = next(l for l in plan.lines if l.id == 0)
    assert root.self_buffers == pytest.approx(0)


def test_predicates_parsed(plan):
    assert "5" in plan.predicates
    assert "CREATED_ON" in plan.predicates["5"]


def test_summary_states_what_a_plan_cannot_tell_you(plan):
    text = summarize_plan(plan)
    assert "Buffers per row returned" in text
    assert "Not determinable from this plan" in text


def test_explain_plan_output_is_refused():
    """Estimates without actuals cannot support a cardinality finding."""
    estimates_only = """
Plan hash value: 123456

---------------------------------------------------------
| Id  | Operation          | Name   | Rows  | Cost (%CPU)|
---------------------------------------------------------
|   0 | SELECT STATEMENT   |        |    10 |     3   (0)|
|   1 |  TABLE ACCESS FULL | ORDERS |    10 |     3   (0)|
---------------------------------------------------------
"""
    with pytest.raises(EstimatesOnlyPlan) as excinfo:
        parse_plan_string(estimates_only)
    assert "GATHER_PLAN_STATISTICS" in str(excinfo.value)


def test_non_plan_input_rejected():
    with pytest.raises(NotAnExecutionPlan):
        parse_plan_string("just some prose with no row source table")
