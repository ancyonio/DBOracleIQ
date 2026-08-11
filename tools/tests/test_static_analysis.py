"""Tests for repository static analysis: security scan, dependency graph,
version lint — the P1-5, P1-6 and P2-5 capabilities."""

from __future__ import annotations

import pytest

from oracle_diag.depgraph import build_graph
from oracle_diag.depgraph import summarize as summarize_graph
from oracle_diag.security_scan import scan_repository
from oracle_diag.version_lint import lint_repository, parse_version

from conftest import FIXTURES, REPO_FIXTURE, SQL_ROOT

INSECURE = FIXTURES / "repo_insecure"


# ---------------------------------------------------------------------------
# Security scan (P1-5)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def insecure():
    return scan_repository(INSECURE)


def test_concatenated_predicate_is_critical(insecure):
    finding = next(f for f in insecure.findings if f.line == 10)
    assert finding.severity == "CRITICAL"
    assert finding.verdict == "UNSAFE"
    assert "p_filter" in finding.why


def test_concatenated_table_name_is_critical(insecure):
    """The classic 'DELETE FROM ' || p_table with no DBMS_ASSERT."""
    finding = next(f for f in insecure.findings if f.line == 17)
    assert finding.severity == "CRITICAL"
    assert finding.verdict == "UNSAFE"


def test_dbms_assert_protected_site_is_not_flagged(insecure):
    """The archive() procedure validates the identifier and binds the value."""
    assert not [f for f in insecure.findings if f.line in (24, 25, 26)]
    assert insecure.safe_sites >= 2


def test_protection_is_per_variable_not_per_proximity():
    """DBMS_ASSERT in a neighbouring procedure must not launder an unsafe site.

    This was a real defect: a fixed line window bled across procedure
    boundaries and downgraded an injection to 'review'.
    """
    unsafe = [f for f in scan_repository(INSECURE).findings if f.verdict == "UNSAFE"]
    assert len(unsafe) == 2


def test_swallowed_exception_detected(insecure):
    assert any(f.rule == "swallowed-exception" for f in insecure.findings)


def test_privilege_rules_detected(insecure):
    rules = {f.rule for f in insecure.findings}
    assert "excessive-privilege" in rules      # GRANT SELECT ANY TABLE
    assert "grant-to-public" in rules


def test_definer_rights_with_dynamic_sql_flagged(insecure):
    assert any(f.rule == "implicit-definer-rights-with-dynamic-sql" for f in insecure.findings)


def test_blocking_findings_are_high_or_critical(insecure):
    assert insecure.blocking
    assert all(f.severity in ("CRITICAL", "HIGH") for f in insecure.blocking)


def test_clean_repository_produces_no_findings():
    """No false positives on well-written code — a noisy scanner gets ignored."""
    assert scan_repository(REPO_FIXTURE).findings == []


def test_application_schema_is_clean():
    """The shipped sql/ tree must pass its own security gate."""
    result = scan_repository(SQL_ROOT)
    assert result.blocking == [], [f"{f.file}:{f.line} {f.rule}" for f in result.blocking]


# ---------------------------------------------------------------------------
# Dependency graph (P1-6)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def graph():
    return build_graph(SQL_ROOT)


def test_objects_are_discovered_with_kind_and_location(graph):
    charges = graph.nodes["BILLING_CHARGES"]
    assert charges.kind == "TABLE"
    assert charges.file.endswith("01_billing_schema.sql")
    assert charges.line > 0


def test_package_body_depends_on_the_tables_it_touches(graph):
    assert "BILLING_CHARGES" in graph.nodes["PKG_BILLING"].depends_on
    assert "BILLING_RATES" in graph.nodes["PKG_BILLING"].depends_on


def test_blast_radius_of_a_table(graph):
    impact = {name for name, _, _ in graph.impact("BILLING_CHARGES")}
    assert "PKG_BILLING" in impact
    assert "IX_BILLING_CHARGES_RUN" in impact
    assert "UT_PKG_BILLING" in impact


def test_foreign_key_edge_recorded(graph):
    assert graph.nodes["BILLING_CHARGES"].depends_on.get("BILLING_RATES") == "fk"


def test_comments_and_literals_do_not_create_phantom_objects(graph):
    """Prose in comments produced objects named PER, THE and LOG before the fix."""
    for phantom in ("PER", "THE", "LOG", "SELECT", "VALUES"):
        assert phantom not in graph.nodes
        assert phantom not in graph.unresolved


def test_unresolved_references_are_reported_not_hidden(graph):
    text = summarize_graph(graph)
    assert "Referenced but not declared" in text
    assert "DBA_DEPENDENCIES" in text     # the caveat must be stated


def test_impact_is_empty_for_unknown_object(graph):
    assert graph.impact("NO_SUCH_TABLE") == []


# ---------------------------------------------------------------------------
# Version lint (P2-5)
# ---------------------------------------------------------------------------

def test_version_ordering():
    assert parse_version("23ai") > parse_version("19c")
    assert parse_version("19c") > parse_version("12.2")
    assert parse_version("12.2") > parse_version("12.1")


def test_feature_above_target_is_an_error(tmp_path):
    (tmp_path / "t.sql").write_text(
        "CREATE TABLE demo (id NUMBER, embedding VECTOR(768));\n"
        "CREATE TABLE IF NOT EXISTS demo2 (id NUMBER);\n",
        encoding="utf-8",
    )
    result = lint_repository(tmp_path, target="19c")
    features = {f.feature for f in result.errors}
    assert "VECTOR datatype (AI Vector Search)" in features
    assert "IF NOT EXISTS in DDL" in features


def test_same_feature_is_fine_on_a_newer_target(tmp_path):
    (tmp_path / "t.sql").write_text("CREATE TABLE d (v VECTOR(768));\n", encoding="utf-8")
    assert lint_repository(tmp_path, target="23ai").errors == []


def test_deprecated_constructs_warn(tmp_path):
    (tmp_path / "t.sql").write_text(
        "SELECT /*+ RULE */ x FROM t;\nBEGIN DBMS_JOB.SUBMIT(j, 'x'); END;\n",
        encoding="utf-8",
    )
    result = lint_repository(tmp_path, target="19c")
    warnings = {f.feature for f in result.findings if f.severity == "WARNING"}
    assert "RULE hint" in warnings
    assert "DBMS_JOB package" in warnings


def test_shipped_sql_compiles_against_the_declared_target():
    """Everything this repository ships must be valid on its stated target."""
    result = lint_repository(SQL_ROOT, target="19c")
    assert result.errors == [], [f"{f.file}:{f.line} {f.feature}" for f in result.errors]


def test_shipped_sql_has_no_deprecated_constructs():
    result = lint_repository(SQL_ROOT, target="19c")
    deprecated = [f for f in result.findings if f.severity == "WARNING"]
    assert deprecated == [], [f"{f.file}:{f.line} {f.feature}" for f in deprecated]


def test_hints_are_not_treated_as_comments(tmp_path):
    """Stripping /* */ naively would hide the RULE hint entirely."""
    (tmp_path / "t.sql").write_text("SELECT /*+ RULE */ x FROM t;\n", encoding="utf-8")
    assert any(f.feature == "RULE hint" for f in lint_repository(tmp_path).findings)
