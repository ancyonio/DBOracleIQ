"""ADDM report ingestion — Section 17.12.

ADDM is Oracle's own automated diagnosis. The temptation is to repeat it, which
is worthless: a solution that echoes "run SQL Tuning Advisor" has added nothing
and has quietly outsourced its judgement.

This module ingests ADDM findings *with their impact percentages* so the
analysis can do the one thing that is actually useful — **agree or disagree
explicitly, with reasoning**, having ranked the same workload by DB Time from
the AWR independently.

ADDM recommendations that require the Tuning Pack (SQL Tuning Advisor, SQL
Profiles) are flagged as such, because acting on them has a licensing
consequence the report itself does not mention.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from .html_tables import extract_tables
from .numbers import clean_text, to_float

#: Recommendation types that require the Tuning Pack on top of Diagnostics.
_TUNING_PACK_MARKERS = re.compile(
    r"SQL Tuning Advisor|SQL Profile|Automatic SQL Tuning|SQL Access Advisor",
    re.IGNORECASE,
)

#: ADDM advice this solution must never repeat verbatim as its own finding.
_DELEGATING_ADVICE = re.compile(
    r"run\s+(the\s+)?SQL\s+Tuning\s+Advisor|investigate\s+the\s+application",
    re.IGNORECASE,
)

_FINDING_RE = re.compile(
    r"FINDING\s+(\d+)\s*:\s*([\d.]+)?\s*%?\s*(?:impact\s*)?\(?([^)\n]*)\)?",
    re.IGNORECASE,
)
_IMPACT_RE = re.compile(r"([\d.]+)\s*%\s*impact", re.IGNORECASE)
_SQL_ID_RE = re.compile(r"\b([0-9a-z]{13})\b")


@dataclass
class AddmRecommendation:
    action: str
    rationale: str = ""
    requires_tuning_pack: bool = False
    is_delegating: bool = False


@dataclass
class AddmFinding:
    number: Optional[int]
    title: str
    impact_pct: Optional[float] = None
    impact_seconds: Optional[float] = None
    recommendations: List[AddmRecommendation] = field(default_factory=list)
    sql_ids: List[str] = field(default_factory=list)
    #: Verbatim block, used to detect which wait events ADDM is talking about.
    body: str = ""

    @property
    def requires_tuning_pack(self) -> bool:
        return any(r.requires_tuning_pack for r in self.recommendations)


@dataclass
class AddmReport:
    source_path: str = ""
    db_name: str = ""
    instance: str = ""
    analysis_period: str = ""
    db_time_seconds: Optional[float] = None
    findings: List[AddmFinding] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    @property
    def ranked(self) -> List[AddmFinding]:
        return sorted(self.findings, key=lambda f: -(f.impact_pct or 0))


class NotAnAddmReport(ValueError):
    pass


def parse_addm(path: str | Path) -> AddmReport:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    report = parse_addm_string(text)
    report.source_path = str(path)
    return report


def parse_addm_string(text: str) -> AddmReport:
    if not re.search(r"ADDM Report|Automatic Database Diagnostic", text, re.IGNORECASE):
        raise NotAnAddmReport("No ADDM report marker found.")

    # HTML reports carry the same prose inside table cells; flatten to text.
    if "<table" in text.lower() or "<html" in text.lower():
        text = _flatten_html(text)

    report = AddmReport()
    _header(report, text)
    report.findings = _findings(text)
    _annotate(report)
    return report


def _flatten_html(html: str) -> str:
    lines: List[str] = []
    for table in extract_tables(html):
        for row in [table.headers] + table.rows:
            cell_text = " ".join(clean_text(c) for c in row if clean_text(c))
            if cell_text:
                lines.append(cell_text)
    # Keep any prose outside tables too.
    stripped = re.sub(r"<[^>]+>", "\n", html)
    lines.extend(l.strip() for l in stripped.splitlines() if l.strip())
    return "\n".join(lines)


def _header(report: AddmReport, text: str) -> None:
    db = re.search(r"Database\s*(?:Name)?\s*[:=]\s*(\S+)", text, re.IGNORECASE)
    if db:
        report.db_name = db.group(1)
    inst = re.search(r"Instance\s*[:=]\s*(\S+)", text, re.IGNORECASE)
    if inst:
        report.instance = inst.group(1)
    period = re.search(r"Analysis Period\s*[:=]?\s*(.+)", text, re.IGNORECASE)
    if period:
        report.analysis_period = clean_text(period.group(1))[:120]
    db_time = re.search(r"Average Database Time.*?([\d.,]+)", text, re.IGNORECASE)
    if db_time:
        report.db_time_seconds = to_float(db_time.group(1))


def _findings(text: str) -> List[AddmFinding]:
    findings: List[AddmFinding] = []
    blocks = re.split(r"(?=FINDING\s+\d+\s*:)", text, flags=re.IGNORECASE)
    for block in blocks:
        header = _FINDING_RE.search(block)
        if not header:
            continue
        number = int(header.group(1))
        impact_match = _IMPACT_RE.search(block)
        impact_pct = to_float(impact_match.group(1)) if impact_match else to_float(header.group(2))

        # ADDM puts the impact on the FINDING line and the description on the
        # following prose lines, above the first RECOMMENDATION. Take whichever
        # carries actual text.
        lines = block.splitlines()
        title = re.sub(r"^FINDING\s+\d+\s*:\s*", "", lines[0], flags=re.IGNORECASE)
        title = re.sub(r"[\d.]+\s*%\s*impact\s*\(?[^)]*\)?\s*", "", title, flags=re.IGNORECASE)
        title = clean_text(title).strip(" -:")
        if not title:
            description: List[str] = []
            for line in lines[1:]:
                if re.match(r"\s*RECOMMENDATION\s+\d+", line, re.IGNORECASE):
                    break
                stripped = line.strip()
                if not stripped or set(stripped) <= {"-", "="}:
                    continue
                description.append(stripped)
                if len(" ".join(description)) > 200:
                    break
            title = clean_text(" ".join(description))[:200]

        seconds = re.search(r"\(([\d.,]+)\s*seconds?\)", block, re.IGNORECASE)

        finding = AddmFinding(
            number=number,
            title=title or f"ADDM finding {number}",
            body=clean_text(block)[:1200],
            impact_pct=impact_pct,
            impact_seconds=to_float(seconds.group(1)) if seconds else None,
            sql_ids=sorted(set(_SQL_ID_RE.findall(block))),
        )
        finding.recommendations = _recommendations(block)
        findings.append(finding)
    return findings


def _recommendations(block: str) -> List[AddmRecommendation]:
    recommendations: List[AddmRecommendation] = []
    for chunk in re.split(r"(?=RECOMMENDATION\s+\d+\s*:)", block, flags=re.IGNORECASE)[1:]:
        lines = [l.strip() for l in chunk.splitlines() if l.strip()]
        if not lines:
            continue
        action = re.sub(r"^RECOMMENDATION\s+\d+\s*:\s*", "", lines[0], flags=re.IGNORECASE)
        rationale = ""
        rationale_match = re.search(r"RATIONALE\s*:?\s*(.+)", chunk, re.IGNORECASE | re.DOTALL)
        if rationale_match:
            rationale = clean_text(rationale_match.group(1))[:400]
        recommendations.append(
            AddmRecommendation(
                action=clean_text(action),
                rationale=rationale,
                requires_tuning_pack=bool(_TUNING_PACK_MARKERS.search(chunk)),
                is_delegating=bool(_DELEGATING_ADVICE.search(chunk)),
            )
        )
    return recommendations


def _annotate(report: AddmReport) -> None:
    if any(f.requires_tuning_pack for f in report.findings):
        report.notes.append(
            "One or more ADDM recommendations require the Oracle Tuning Pack "
            "(SQL Tuning Advisor / SQL Profiles) in addition to the Diagnostics Pack. "
            "Confirm entitlement before acting on them."
        )
    if any(r.is_delegating for f in report.findings for r in f.recommendations):
        report.notes.append(
            "ADDM delegates part of its advice to another advisor. Repeating that "
            "verbatim is not analysis — form an independent view from the AWR DB Time "
            "ranking and state where you agree or disagree."
        )
    if not report.findings:
        report.notes.append("No ADDM findings could be parsed from this report.")


# ---------------------------------------------------------------------------
# Correlation with the independent AWR ranking
# ---------------------------------------------------------------------------

@dataclass
class AddmComparison:
    agreed: List[str] = field(default_factory=list)
    addm_only: List[str] = field(default_factory=list)
    awr_only: List[str] = field(default_factory=list)


def _subjects(text: str) -> set:
    """Identifiable subjects in a piece of analysis text.

    A subject is something both analyses can name unambiguously: a SQL_ID or a
    curated wait event. Matching on subjects rather than wording is what makes
    "we agree" a checkable statement instead of a stylistic coincidence.
    """
    from . import waits  # local import keeps the module dependency-light

    blob = (text or "").lower()
    found = {s for s in _SQL_ID_RE.findall(blob)}
    for knowledge in waits.KNOWLEDGE:
        # Turn the KB's regex back into the literal event name it matches.
        literal = re.sub(r"[\^\$\(\)\?\:\\]|\|.*$", "", knowledge.pattern).strip()
        if literal and len(literal) > 6 and literal.lower() in blob:
            found.add(literal.lower())
    return found


def compare_with_findings(addm: AddmReport, awr_findings) -> AddmComparison:
    """Where does ADDM agree with our own DB Time ranking, and where not?

    Agreement is decided on the *subjects* both name — SQL_IDs and wait events —
    not on wording, so a match means both analyses pointed at the same object.
    """
    comparison = AddmComparison()

    awr_index = []
    for f in awr_findings:
        blob = " ".join([f.title or "", f.affected or "", f.metric or "", f.root_cause or ""])
        awr_index.append((f, _subjects(blob)))
    awr_subjects = set().union(*(s for _, s in awr_index)) if awr_index else set()

    matched_awr = set()
    for finding in addm.ranked:
        subjects = _subjects(" ".join([finding.title, finding.body, " ".join(finding.sql_ids)]))
        overlap = subjects & awr_subjects
        label = f"ADDM {finding.number}: {finding.title}" + (
            f" — {finding.impact_pct:.1f}% impact" if finding.impact_pct is not None else ""
        )
        if overlap:
            shared = ", ".join(sorted(overlap)[:3])
            comparison.agreed.append(f"{label}  [same subject: {shared}]")
            for f, subs in awr_index:
                if subs & overlap:
                    matched_awr.add(id(f))
        else:
            comparison.addm_only.append(label)

    for f, subs in awr_index:
        if id(f) not in matched_awr and subs and (f.pct_db_time or 0) >= 5:
            comparison.awr_only.append(f.title)
    return comparison


def summarize(addm: AddmReport, comparison: Optional[AddmComparison] = None) -> str:
    out: List[str] = ["# ADDM Findings", ""]
    out.append(f"- Source: `{addm.source_path}`")
    if addm.analysis_period:
        out.append(f"- Analysis period: {addm.analysis_period}")
    if addm.db_time_seconds is not None:
        out.append(f"- Average database time: {addm.db_time_seconds:,.1f} s")
    out.append("")

    if addm.findings:
        out.append("| # | Finding | Impact | SQL_IDs | Tuning Pack |")
        out.append("|---:|---|---:|---|---|")
        for f in addm.ranked:
            impact = "n/a" if f.impact_pct is None else f"{f.impact_pct:.1f}%"
            sql = ", ".join(f"`{s}`" for s in f.sql_ids[:3]) or "—"
            out.append(
                f"| {f.number} | {f.title} | {impact} | {sql} | "
                f"{'YES' if f.requires_tuning_pack else 'no'} |"
            )
        out.append("")

    if comparison:
        out.append("## Agreement with the DB Time ranking")
        out.append("")
        out.append("Stated explicitly, because silently repeating ADDM is not analysis.")
        out.append("")
        if comparison.agreed:
            out.append("**Agree** — both analyses point at the same subject:")
            for item in comparison.agreed:
                out.append(f"- {item}")
            out.append("")
        if comparison.addm_only:
            out.append("**ADDM raises, our DB Time ranking does not** — check whether the "
                       "finding falls below the materiality threshold, or whether we missed it:")
            for item in comparison.addm_only:
                out.append(f"- {item}")
            out.append("")
        if comparison.awr_only:
            out.append("**We raise, ADDM does not** — ADDM's impact model differs from a "
                       "straight DB Time ranking; state which you are acting on:")
            for item in comparison.awr_only:
                out.append(f"- {item}")
            out.append("")

    if addm.notes:
        out.append("## Notes")
        out.append("")
        for note in addm.notes:
            out.append(f"- {note}")
    return "\n".join(out)
