"""GitHub Copilot wiring contract.

`test_agent_contracts.py` proves the *authored* assets under `.claude/` carry
the doctrine. This module proves those assets actually reach GitHub Copilot.

The failure mode it exists to prevent: a repository that documents eighteen
Oracle specialists, ships them in `.claude/`, and gives a Copilot user none of
them — the capability is claimed, the file exists, and the runtime never loads
it. Copilot reads `.github/agents/<name>.agent.md` and
`.github/skills/<name>/SKILL.md`; Claude reads `.claude/`. Both are generated
from one source by `scripts/sync-copilot-assets.sh`, so drift between them is a
build failure rather than a support ticket.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import REPO_ROOT

CLAUDE_AGENTS = REPO_ROOT / ".claude" / "agents"
CLAUDE_SKILLS = REPO_ROOT / ".claude" / "skills"
COPILOT_AGENTS = REPO_ROOT / ".github" / "agents"
COPILOT_SKILLS = REPO_ROOT / ".github" / "skills"
COPILOT_INSTRUCTIONS = REPO_ROOT / ".github" / "copilot-instructions.md"
AGENTS_MD = REPO_ROOT / "AGENTS.md"

CLAUDE_AGENT_FILES = sorted(CLAUDE_AGENTS.glob("*.md"))
CLAUDE_SKILL_FILES = sorted(CLAUDE_SKILLS.glob("*/SKILL.md"))
COPILOT_AGENT_FILES = sorted(COPILOT_AGENTS.glob("*.agent.md"))
COPILOT_SKILL_FILES = sorted(COPILOT_SKILLS.glob("*/SKILL.md"))

# GitHub caps a custom agent's prompt body.
COPILOT_BODY_LIMIT = 30_000

# Copilot's tool aliases. A Claude tool name here is silently ignored, leaving
# an agent that looks tool-equipped and is not.
COPILOT_TOOL_ALIASES = {"execute", "read", "edit", "search", "agent", "web", "todo"}
CLAUDE_TOOL_NAMES = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "Agent"}


def split_frontmatter(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, f"{path} has no YAML frontmatter"
    return match.group(1), text[match.end():]


def key(frontmatter: str, name: str) -> str | None:
    match = re.search(rf"^{name}:\s*(.+)$", frontmatter, re.MULTILINE)
    return match.group(1).strip() if match else None


# ---------------------------------------------------------------------------
# Parity — every authored asset reaches Copilot, and nothing extra appears
# ---------------------------------------------------------------------------

def test_every_claude_agent_has_a_copilot_agent():
    authored = {p.stem for p in CLAUDE_AGENT_FILES}
    generated = {p.name[: -len(".agent.md")] for p in COPILOT_AGENT_FILES}
    assert authored == generated, (
        "run: bash scripts/sync-copilot-assets.sh — "
        f"missing from Copilot: {sorted(authored - generated)}; "
        f"orphaned in Copilot: {sorted(generated - authored)}"
    )


def test_every_claude_skill_has_a_copilot_skill():
    authored = {p.parent.name for p in CLAUDE_SKILL_FILES}
    generated = {p.parent.name for p in COPILOT_SKILL_FILES}
    assert authored == generated, (
        "run: bash scripts/sync-copilot-assets.sh — "
        f"missing from Copilot: {sorted(authored - generated)}; "
        f"orphaned in Copilot: {sorted(generated - authored)}"
    )


@pytest.mark.parametrize("path", COPILOT_AGENT_FILES,
                         ids=lambda p: p.name[: -len(".agent.md")])
def test_copilot_agent_body_matches_its_source(path):
    """The advice must be identical on both runtimes.

    Only the generated-file banner may differ; if the substance diverges, the
    same named agent gives Copilot users and Claude users different answers.
    """
    name = path.name[: -len(".agent.md")]
    _, generated = split_frontmatter(path)
    _, authored = split_frontmatter(CLAUDE_AGENTS / f"{name}.md")
    generated = re.sub(r"<!--.*?-->", "", generated, flags=re.DOTALL).strip()
    assert generated == authored.strip()


@pytest.mark.parametrize("path", COPILOT_SKILL_FILES, ids=lambda p: p.parent.name)
def test_copilot_skill_body_matches_its_source(path):
    _, generated = split_frontmatter(path)
    _, authored = split_frontmatter(CLAUDE_SKILLS / path.parent.name / "SKILL.md")
    generated = re.sub(r"<!--.*?-->", "", generated, flags=re.DOTALL).strip()
    assert generated == authored.strip()


# ---------------------------------------------------------------------------
# The generated files must satisfy GitHub's schema, not Claude's
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("path", COPILOT_AGENT_FILES,
                         ids=lambda p: p.name[: -len(".agent.md")])
def test_copilot_agent_frontmatter_is_valid(path):
    frontmatter, body = split_frontmatter(path)
    base = path.name[: -len(".agent.md")]

    description = key(frontmatter, "description")
    assert description, "GitHub requires 'description' on a custom agent"
    assert len(description) >= 40, "a terse description will not route"

    name = key(frontmatter, "name")
    assert name == base, "name must match the filename or the override hierarchy misfires"

    # `model: inherit` is a Claude value with no Copilot equivalent; the
    # generator drops it, and omitting `model` inherits the session model.
    assert key(frontmatter, "model") != "inherit"

    assert len(body) <= COPILOT_BODY_LIMIT, (
        f"body is {len(body)} chars; GitHub Copilot's limit is {COPILOT_BODY_LIMIT}"
    )


@pytest.mark.parametrize("path", COPILOT_AGENT_FILES,
                         ids=lambda p: p.name[: -len(".agent.md")])
def test_copilot_agent_tools_are_translated(path):
    frontmatter, _ = split_frontmatter(path)
    tools = key(frontmatter, "tools")
    if tools is None:
        return  # no tools declared means all tools, which is a valid choice
    aliases = re.findall(r"'([^']+)'", tools)
    assert aliases, f"unparsable tool list: {tools}"
    untranslated = [a for a in aliases if a in CLAUDE_TOOL_NAMES]
    assert not untranslated, f"untranslated Claude tool name(s): {untranslated}"
    unknown = [a for a in aliases if a not in COPILOT_TOOL_ALIASES]
    assert not unknown, f"not a GitHub Copilot tool alias: {unknown}"


@pytest.mark.parametrize("path", COPILOT_SKILL_FILES, ids=lambda p: p.parent.name)
def test_copilot_skill_frontmatter_is_valid(path):
    frontmatter, _ = split_frontmatter(path)
    name = key(frontmatter, "name")
    assert name == path.parent.name, "name must match the directory or routing breaks"
    # The description is folded YAML, so read it from the raw block.
    assert re.search(r"USE FOR|Triggers:", frontmatter, re.IGNORECASE), (
        "the description must say when to use the skill, or Copilot will never select it"
    )


@pytest.mark.parametrize("path", COPILOT_AGENT_FILES + COPILOT_SKILL_FILES,
                         ids=lambda p: p.parent.name if p.name == "SKILL.md" else p.name)
def test_generated_files_say_they_are_generated(path):
    """A hand-edit of a generated file is lost on the next sync — say so in it."""
    text = path.read_text(encoding="utf-8")
    assert "sync-copilot-assets.sh" in text
    assert "Do not edit this copy" in text


# ---------------------------------------------------------------------------
# Coverage against the review specification
# ---------------------------------------------------------------------------

# ValidationPrompt.md §6 names the agents an enterprise solution must have.
# Mapping each to a real file is what stops the catalogue drifting back into a
# list of aspirations.
SPEC_AGENTS = {
    "6.1 Oracle Code Analysis": "oracle-code-analyst",
    "6.2 SQL Optimization": "oracle-sql-tuner",
    "6.3 PL/SQL Optimization": "oracle-plsql-optimizer",
    "6.4 Bulk Processing": "oracle-bulk-processing-advisor",
    "6.5 Index Optimization": "oracle-index-advisor",
    "6.6 Partitioning Optimization": "oracle-partitioning-advisor",
    "6.7 Materialized View Optimization": "oracle-mview-advisor",
    "6.8 PL/SQL Security": "oracle-security-reviewer",
    "6.9 Transaction & Concurrency": "oracle-transaction-analyst",
    "6.10 Error Handling": "oracle-error-handling-reviewer",
    "6.11 Oracle Security": "oracle-security-reviewer",
    "6.12 Oracle Performance Diagnostics": "oracle-diagnostics-advisor",
    "6.13 Scheduler": "oracle-scheduler-analyst",
    "6.14 Legacy Modernization": "oracle-legacy-modernizer",
    "6.15 Oracle Version Migration": "oracle-version-migration-analyst",
    "6.16 AWR Analysis": "oracle-awr-analyst",
    "6.17 ASH / Blocking Analysis": "oracle-ash-analyst",
    "6.18 AWR Comparison & Regression": "oracle-regression-analyst",
    "30 Agent Orchestration": "oracle-review-orchestrator",
}


@pytest.mark.parametrize("section,agent", sorted(SPEC_AGENTS.items()))
def test_specification_agent_is_implemented_on_both_runtimes(section, agent):
    assert (CLAUDE_AGENTS / f"{agent}.md").is_file(), f"§{section}: no Claude agent"
    assert (COPILOT_AGENTS / f"{agent}.agent.md").is_file(), f"§{section}: no Copilot agent"


@pytest.mark.parametrize("agent", sorted(set(SPEC_AGENTS.values())))
def test_specification_agent_is_listed_in_the_source_of_truth(agent):
    """An agent AGENTS.md never names is one no reader will find."""
    assert agent in AGENTS_MD.read_text(encoding="utf-8")


def test_copilot_entry_point_advertises_agents_and_skills():
    """copilot-instructions.md is the only file Copilot always loads.

    If it does not mention the agent and skill directories, a Copilot user has
    no way to discover that eighteen specialists exist.
    """
    text = COPILOT_INSTRUCTIONS.read_text(encoding="utf-8")
    assert "agents/" in text
    assert "skills/" in text
    assert "oracle_diag" in text, "the evidence toolchain must be the default path"


# ---------------------------------------------------------------------------
# Generated catalogue tables
# ---------------------------------------------------------------------------

CATALOGUE_TARGETS = [REPO_ROOT / "README.md", REPO_ROOT / "AGENTS.md"]
CATALOGUE_KEYS = ["prompts", "skills", "agents"]


def catalogue_block(path: Path, key: str) -> str:
    """The text between a catalogue's markers, or '' if the markers are absent."""
    match = re.search(
        rf"<!-- catalogue:{key}:start -->(.*?)<!-- catalogue:{key}:end -->",
        path.read_text(encoding="utf-8"),
        re.DOTALL,
    )
    return match.group(1) if match else ""


@pytest.mark.parametrize("path", CATALOGUE_TARGETS, ids=lambda p: p.name)
@pytest.mark.parametrize("key", CATALOGUE_KEYS)
def test_catalogue_markers_are_present(key, path):
    """Losing a marker pair silently freezes that table at its last value."""
    assert catalogue_block(path, key), (
        f"{path.name} has no <!-- catalogue:{key}:start/end --> markers; "
        "sync_catalogues.py would skip it and the table would go stale"
    )


@pytest.mark.parametrize("path", CATALOGUE_TARGETS, ids=lambda p: p.name)
def test_generated_agent_catalogue_lists_every_agent(path):
    block = catalogue_block(path, "agents")
    for agent in sorted(p.stem for p in CLAUDE_AGENT_FILES):
        assert f"`{agent}`" in block, (
            f"{path.name} agent catalogue is missing {agent} — "
            "run: python scripts/sync_catalogues.py"
        )


@pytest.mark.parametrize("path", CATALOGUE_TARGETS, ids=lambda p: p.name)
def test_generated_skill_catalogue_lists_every_skill(path):
    block = catalogue_block(path, "skills")
    for skill in sorted(p.parent.name for p in CLAUDE_SKILL_FILES):
        assert f"`{skill}`" in block, (
            f"{path.name} skill catalogue is missing {skill} — "
            "run: python scripts/sync_catalogues.py"
        )


@pytest.mark.parametrize("path", CATALOGUE_TARGETS, ids=lambda p: p.name)
def test_generated_prompt_catalogue_lists_every_prompt(path):
    block = catalogue_block(path, "prompts")
    for prompt in sorted(p.name for p in (REPO_ROOT / ".github" / "prompts").glob("*.prompt.md")):
        assert f"`{prompt}`" in block, (
            f"{path.name} prompt catalogue is missing {prompt} — "
            "run: python scripts/sync_catalogues.py"
        )


@pytest.mark.parametrize("path", CATALOGUE_TARGETS, ids=lambda p: p.name)
@pytest.mark.parametrize("key", CATALOGUE_KEYS)
def test_generated_tables_say_they_are_generated(key, path):
    """A hand-edit inside the markers is lost on the next sync — say so in it."""
    assert "sync_catalogues.py" in catalogue_block(path, key)


def test_the_two_documents_carry_identical_catalogues():
    """README and AGENTS.md must never describe different capability sets.

    They are written for different readers — a human and the AI — but a reader
    comparing them should never find one listing an agent the other does not.
    """
    for key in CATALOGUE_KEYS:
        blocks = [catalogue_block(p, key) for p in CATALOGUE_TARGETS]
        names = [set(re.findall(r"^\| (`[^`]+`) \|", b, re.MULTILINE)) for b in blocks]
        assert names[0] == names[1], (
            f"{key} catalogue differs between README.md and AGENTS.md: "
            f"symmetric difference {sorted(names[0] ^ names[1])}"
        )


def test_line_endings_are_pinned_for_the_linux_ci_runner():
    """A CRLF checkout breaks every CI validation job.

    The repository is authored on Windows, where `core.autocrlf=true` is the
    common default, and runs on ubuntu-latest. bash refuses a script with CRLF
    line endings — `$'\\r': command not found` on line 1 — so all four
    validation scripts fail before they check anything, and the sync gate
    reports spurious drift. `.gitattributes` is the only durable fix; asserting
    the file's *content* rather than the working tree's line endings keeps this
    test meaningful on a machine that has not yet renormalised.
    """
    attrs = REPO_ROOT / ".gitattributes"
    assert attrs.is_file(), "no .gitattributes — a Windows checkout will ship CRLF to Linux CI"
    text = attrs.read_text(encoding="utf-8")
    for pattern in ("* text=auto eol=lf", "*.sh", "*.sql", "*.py", "*.md"):
        assert pattern in text, f".gitattributes does not pin line endings for {pattern}"


def test_agents_md_no_longer_claims_copilot_lacks_agents_or_skills():
    """This claim was true once and is now false.

    Leaving it in tells a Copilot user the capability does not exist, which is
    a worse outcome than not shipping it.
    """
    text = re.sub(r"\s+", " ", AGENTS_MD.read_text(encoding="utf-8"))
    for stale in (
        "GitHub Copilot has no skills mechanism",
        "GitHub Copilot has no agent runtime",
        "Agents are a Claude capability",
    ):
        assert stale not in text, f"stale claim still in AGENTS.md: {stale}"
