"""SQL_ID -> repository correlation tests — Section 17.7."""

from __future__ import annotations

import pytest

from oracle_diag.awr_parser import parse_awr
from oracle_diag.correlate import (
    build_repo_index,
    compute_sql_id,
    correlate,
    is_recursive_sql,
    match_confidence,
    normalize_sql,
    similarity,
)

from conftest import FIXTURES, REPO_FIXTURE


@pytest.fixture(scope="module")
def index():
    return build_repo_index(REPO_FIXTURE)


@pytest.fixture(scope="module")
def result(index):
    return correlate(parse_awr(FIXTURES / "awr_19c_billing.html"), index)


# --- SQL_ID algorithm ------------------------------------------------------

def test_sql_id_matches_oracle_for_known_statements():
    """Known-good pairs computed by Oracle itself (V$SQL.SQL_ID)."""
    assert compute_sql_id("select 1 from dual") == "520mkxqpf15q8"
    assert compute_sql_id("select * from dual") == "a5ks9fhw2v9s1"


def test_sql_id_is_13_characters():
    assert len(compute_sql_id("SELECT sysdate FROM dual")) == 13


def test_sql_id_is_whitespace_sensitive_like_oracle():
    assert compute_sql_id("select 1 from dual") != compute_sql_id("select  1 from dual")


# --- normalisation ---------------------------------------------------------

def test_normalisation_folds_case_whitespace_literals_and_binds():
    a = "SELECT x FROM t WHERE id = 42 AND name = 'Bob'"
    b = "select   x\n  from t\n where ID = :b1 and NAME = 'Alice'"
    assert normalize_sql(a) == normalize_sql(b)


def test_similarity_scores_related_statements_higher():
    a = "SELECT a, b, c FROM orders WHERE status = 'OPEN' AND created_on > :1"
    b = "SELECT a, b, c FROM orders WHERE status = 'OPEN' AND created_on >= :1"
    c = "DELETE FROM audit_log WHERE created_on < :1"
    assert similarity(a, b) > similarity(a, c)


# --- repository index ------------------------------------------------------

def test_index_finds_statements_with_owning_object(index):
    assert index.stats()["files_indexed"] == 1
    owners = {s.owning_object for s in index.statements}
    assert "PKG_BILLING.APPLY_CHARGES" in owners
    assert "PKG_BILLING.SUMMARISE_RUN" in owners


# --- correlation -----------------------------------------------------------

def test_top_sql_matched_to_file_and_line(result):
    matched = {row.sql_id: row for row in result.matched}
    update = matched["3m6xnnx7z3wz5"]
    assert update.repo_file.endswith("pkg_billing.pkb")
    assert update.repo_line == 19
    assert update.repo_object == "PKG_BILLING.APPLY_CHARGES"
    assert update.match_method == "sql_id-exact"
    assert match_confidence(update.match_method) == "HIGH"


def test_exact_match_is_cryptographically_verifiable(index):
    """A HIGH-confidence match means the repo text hashes to the AWR SQL_ID."""
    statement = index.by_sql_id["3m6xnnx7z3wz5"]
    assert compute_sql_id(statement.text.strip().rstrip(";")) == "3m6xnnx7z3wz5"


def test_oracle_internal_sql_is_excluded_from_application_findings(result):
    recursive = {row.sql_id for row in result.recursive}
    assert "2b064ybzkwf1y" in recursive
    assert "2b064ybzkwf1y" not in {row.sql_id for row in result.matched}


def test_recursive_detection():
    assert is_recursive_sql("select /*+ rule */ o.name from obj$ o where o.owner# = :1")
    assert not is_recursive_sql("SELECT name FROM customers WHERE id = :1")


def test_unmatched_sql_is_reported_not_dropped(result):
    unmatched = {row.sql_id for row in result.unmatched}
    assert "9uxbtqnvv1rfz" in unmatched, "ORM SQL must be surfaced, not silently omitted"


def test_all_top_sql_is_accounted_for(result):
    total = len(result.matched) + len(result.unmatched) + len(result.recursive)
    assert total == 4
