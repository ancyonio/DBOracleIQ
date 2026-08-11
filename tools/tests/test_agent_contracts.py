"""Agent and skill contract tests — P2-7.

Agent behaviour was previously asserted only by the wording of a markdown file
that nothing checked. These tests do not prove an agent *behaves* correctly —
no unit test can — but they do prove the instructions it is given still contain
the rules the doctrine depends on. A silent edit that deletes "never state a
number you did not parse" now fails CI instead of shipping.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import REPO_ROOT

AGENT_DIR = REPO_ROOT / ".claude" / "agents"
SKILL_DIR = REPO_ROOT / ".claude" / "skills"
AGENTS_MD = REPO_ROOT / "AGENTS.md"

AGENT_FILES = sorted(AGENT_DIR.glob("*.md"))
SKILL_FILES = sorted(SKILL_DIR.glob("*/SKILL.md"))


def read(path: Path) -> str:
    """File text with whitespace and markdown emphasis normalised.

    These tests assert *content*, not formatting. Matching raw text makes a
    reflowed paragraph fail, which trains maintainers to delete the test — so
    the phrase is checked across line breaks and around `**bold**` markers.
    """
    text = path.read_text(encoding="utf-8")
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", text)


def frontmatter(path: Path) -> str:
    """Raw frontmatter — line structure matters here, so no normalisation."""
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    return parts[1] if len(parts) >= 3 else ""


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------

def test_agents_exist():
    assert len(AGENT_FILES) >= 8


def test_skills_exist():
    assert len(SKILL_FILES) >= 16


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.stem)
def test_agent_frontmatter_complete(path):
    fm = frontmatter(path)
    assert re.search(r"^name:\s*\S+", fm, re.MULTILINE), "agent needs a name"
    assert re.search(r"^description:\s*\S+", fm, re.MULTILINE), "agent needs a description"
    assert re.search(r"^tools:\s*\S+", fm, re.MULTILINE), "agent needs an explicit tool set"
    name = re.search(r"^name:\s*(\S+)", fm, re.MULTILINE).group(1)
    assert name == path.stem, "name must match the filename or delegation breaks"


@pytest.mark.parametrize("path", SKILL_FILES, ids=lambda p: p.parent.name)
def test_skill_frontmatter_routes(path):
    fm = frontmatter(path)
    name = re.search(r"^name:\s*(\S+)", fm, re.MULTILINE)
    assert name, "skill needs a name"
    assert name.group(1) == path.parent.name
    assert re.search(r"USE FOR|Triggers:", fm, re.IGNORECASE), (
        "the description must say when to use the skill, or it will never be selected"
    )


@pytest.mark.parametrize("path", AGENT_FILES + SKILL_FILES,
                         ids=lambda p: p.stem if p.stem != "SKILL" else p.parent.name)
def test_every_asset_is_reachable_from_the_source_of_truth(path):
    """An asset AGENTS.md never mentions may never be loaded at all."""
    identifier = path.stem if path.stem != "SKILL" else path.parent.name
    assert identifier in read(AGENTS_MD)


# ---------------------------------------------------------------------------
# Doctrine carried into the agent instructions
# ---------------------------------------------------------------------------

EVIDENCE_AGENTS = ["oracle-awr-analyst", "oracle-ash-analyst", "oracle-regression-analyst"]


@pytest.mark.parametrize("agent", EVIDENCE_AGENTS)
def test_evidence_agents_state_the_licensing_requirement(agent):
    text = read(AGENT_DIR / f"{agent}.md")
    assert re.search(r"Diagnostics Pack", text), "licensing must be stated every time"


def test_awr_analyst_forbids_recalled_numbers():
    text = read(AGENT_DIR / "oracle-awr-analyst.md")
    assert "Never state an AWR number you did not read" in text
    assert "Not present in the supplied AWR report." in text


def test_awr_analyst_refuses_invalid_windows():
    text = read(AGENT_DIR / "oracle-awr-analyst.md")
    assert "AWR window is not representative" in text
    assert "Produce no" in text or "no recommendations" in text.lower()


def test_awr_analyst_rejects_ratio_tuning():
    text = read(AGENT_DIR / "oracle-awr-analyst.md")
    assert "Ratios are never evidence" in text
    assert "Buffer Hit" in text


def test_awr_analyst_requires_the_not_determinable_section():
    text = read(AGENT_DIR / "oracle-awr-analyst.md")
    assert "Not Determinable From This AWR" in text


def test_ash_analyst_states_the_sampling_caveat():
    text = read(AGENT_DIR / "oracle-ash-analyst.md")
    assert "sampling caveat" in text.lower()
    assert "10 s" in text or "10 seconds" in text


def test_regression_analyst_normalises_before_claiming_regression():
    text = read(AGENT_DIR / "oracle-regression-analyst.md")
    assert "per execution" in text.lower()
    assert "workload growth" in text.lower()


def test_sql_tuner_requires_runtime_plans():
    text = read(AGENT_DIR / "oracle-sql-tuner.md")
    assert "ALLSTATS LAST" in text
    assert "never EXPLAIN PLAN alone" in text     # backticks are normalised away


def test_sql_tuner_gates_hints_behind_justification():
    text = read(AGENT_DIR / "oracle-sql-tuner.md")
    assert "last resort" in text.lower()


def test_security_reviewer_has_blocking_findings():
    text = read(AGENT_DIR / "oracle-security-reviewer.md")
    assert "BLOCK" in text
    assert "DBMS_ASSERT" in text


def test_orchestrator_stops_when_evidence_is_invalid():
    text = read(AGENT_DIR / "oracle-review-orchestrator.md")
    assert "stops at the evidence stage" in text
    assert "Security findings outrank performance findings" in text


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.stem)
def test_no_agent_claims_it_may_execute_changes(path):
    """Nothing in the suite may authorise applying a change without approval."""
    text = read(path).lower()
    forbidden = [
        "automatically apply",
        "apply the change directly",
        "execute the ddl for the user",
        "run the alter system",
    ]
    for phrase in forbidden:
        assert phrase not in text, f"{path.name} appears to authorise unattended execution"


def test_change_risk_skill_marks_the_high_risk_set():
    text = read(SKILL_DIR / "oracle-change-risk-approval" / "SKILL.md")
    for high_risk in ("Transaction boundary", "Trigger changes", "ALTER SYSTEM",
                      "SQL Plan Baseline", "production DDL"):
        assert high_risk.lower() in text.lower()


def test_monitoring_skill_no_longer_teaches_ratio_targets():
    """This skill previously instructed 'buffer cache hit > 95%, soft parse > 90%',
    which is the documented critical failure condition."""
    text = read(SKILL_DIR / "plsql-monitoring-automation" / "SKILL.md")
    assert not re.search(r"buffer cache hit\s*>\s*9", text, re.IGNORECASE)
    assert not re.search(r"soft parse\s*>\s*9", text, re.IGNORECASE)
    assert "corroborating hints only" in text.lower()


# ---------------------------------------------------------------------------
# Doctrine present in the source of truth
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "clause",
    [
        "DB Time is the currency",
        "Ratios are not evidence",
        "AWR numbers are parsed, never recalled",
        "Evidence & Diagnostics Doctrine",
        "Change Risk & Approval",
        "Diagnostics Pack",
        "Statspack",
        "HUMAN APPROVAL" ,
    ],
)
def test_agents_md_carries_the_doctrine(clause):
    text = read(AGENTS_MD)
    assert clause.lower() in text.lower(), f"AGENTS.md no longer states: {clause}"
