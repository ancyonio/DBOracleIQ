"""Redaction tests — Section 17.15 / Section 35.

Sending an unredacted production AWR report to an external model is a Critical
failure condition. These tests prove sensitive content does not survive into
the rendered pack that a model would receive.
"""

from __future__ import annotations

import json

from oracle_diag.awr_parser import parse_awr
from oracle_diag.dbtime import profile_workload
from oracle_diag.findings import build_findings, not_determinable
from oracle_diag.redact import (
    RedactionPolicy,
    Redactor,
    contains_sensitive_markers,
    redact_report,
    redaction_summary,
)
from oracle_diag.report import render_json, render_markdown
from oracle_diag.validity import check_validity

from conftest import FIXTURES


def _analysed(policy=None):
    report = parse_awr(FIXTURES / "awr_19c_billing.html")
    verdict = check_validity(report)
    redact_report(report, policy or RedactionPolicy())
    profile = profile_workload(report)
    findings = build_findings(report, profile)
    return report, verdict, profile, findings


def test_host_db_and_instance_names_are_tokenised():
    report, *_ = _analysed()
    assert report.instance.host.startswith("HOST_")
    assert report.instance.db_name.startswith("DB_")
    assert report.instance.instance_name.startswith("INST_")


def test_email_literal_in_sql_text_does_not_survive():
    report, verdict, profile, findings = _analysed()
    rendered = render_markdown(report, verdict, profile, findings, None, not_determinable(report, None))
    assert "jane.doe@example.com" not in rendered
    assert not contains_sensitive_markers(rendered)


def test_sql_literals_are_replaced_but_statement_shape_survives():
    report, *_ = _analysed()
    text = report.sql_text["9uxbtqnvv1rfz"]
    assert "'OPEN'" not in text
    assert ":L" in text
    assert "SELECT" in text and "FROM orders" in text   # shape kept for correlation


def test_schema_owner_is_tokenised_but_object_name_is_kept_for_correlation():
    report, *_ = _analysed()
    segment = next(s for s in report.segments if s.statistic == "Row Lock Waits")
    assert segment.owner.startswith("SCHEMA_")
    assert segment.segment == "BILLING_CHARGES"


def test_redaction_is_logged_and_reported():
    report, verdict, profile, findings = _analysed()
    assert report.redaction_log, "a silent redaction is as untrustworthy as none"
    summary = redaction_summary(report)
    assert "Redacted before leaving the environment" in summary
    rendered = render_markdown(report, verdict, profile, findings, None, [])
    assert summary in rendered


def test_json_output_is_also_redacted():
    report, verdict, profile, findings = _analysed()
    payload = json.loads(render_json(report, verdict, profile, findings, None, []))
    blob = json.dumps(payload)
    assert "jane.doe@example.com" not in blob
    assert "ora-prod-db01" not in blob
    assert payload["redaction"]["entries"]


def test_local_only_policy_keeps_names_and_says_so():
    report, *_ = _analysed(RedactionPolicy.local_only())
    assert report.instance.db_name == "BILLPRD"
    assert "No redaction applied" in redaction_summary(report)


def test_token_mapping_is_stable():
    redactor = Redactor()
    assert redactor.value("HOST", "db01") == redactor.value("HOST", "db01")
    assert redactor.value("HOST", "db01") != redactor.value("HOST", "db02")


def test_ip_addresses_are_tokenised():
    redactor = Redactor()
    assert "10.24.8.11" not in redactor.free_text("listener on 10.24.8.11 port 1521")
