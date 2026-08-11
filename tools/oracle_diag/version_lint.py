"""Oracle version-target linter — Section 27.

"Do not generate 23ai-specific features when the target database is 19c" was a
rule with nothing enforcing it. This module enforces it: it detects
version-gated syntax and API usage in repository sources and fails when the
code requires a release newer than the declared target.

It also flags deprecated and removed constructs, which is the same problem in
the opposite direction — code that runs today on a release that is going away.

The feature table is deliberately small and high-confidence. A linter that
guesses produces noise, and noise gets switched off.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from .correlate import CODE_EXTENSIONS, DEFAULT_EXCLUDES, iter_sources

#: Canonical release ordering. Values are comparable tuples.
_RELEASES = {
    "11.1": (11, 1), "11g": (11, 2), "11.2": (11, 2),
    "12.1": (12, 1), "12c": (12, 1), "12.2": (12, 2),
    "18c": (18, 0), "18": (18, 0),
    "19c": (19, 0), "19": (19, 0),
    "21c": (21, 0), "21": (21, 0),
    "23ai": (23, 0), "23c": (23, 0), "23": (23, 0),
}


def parse_version(text: str) -> Optional[Tuple[int, int]]:
    key = (text or "").strip().lower()
    if key in _RELEASES:
        return _RELEASES[key]
    match = re.match(r"(\d+)(?:\.(\d+))?", key)
    if match:
        return (int(match.group(1)), int(match.group(2) or 0))
    return None


@dataclass(frozen=True)
class VersionRule:
    pattern: str
    feature: str
    min_version: str
    note: str = ""
    deprecated_in: str = ""
    removed_in: str = ""


#: Features that require a minimum release.
RULES: List[VersionRule] = [
    VersionRule(r"\bVECTOR\s*\(", "VECTOR datatype (AI Vector Search)", "23ai"),
    VersionRule(r"\bJSON\s+DUALITY\s+VIEW\b|\bDUALITY\s+VIEW\b", "JSON Relational Duality View", "23ai"),
    VersionRule(r"\bCREATE\s+(?:TABLE|INDEX|VIEW)\s+IF\s+NOT\s+EXISTS\b", "IF NOT EXISTS in DDL", "23ai"),
    VersionRule(r"\bDROP\s+(?:TABLE|INDEX|VIEW)\s+IF\s+EXISTS\b", "IF EXISTS in DDL", "23ai"),
    VersionRule(r"^\s*\w+\s+BOOLEAN\s*(?:,|\)|NOT\s+NULL|DEFAULT)", "BOOLEAN column datatype", "23ai",
                note="PL/SQL BOOLEAN has existed for decades; a BOOLEAN *column* is 23ai."),
    VersionRule(r"\bBLOCKCHAIN\s+TABLE\b", "Blockchain table", "21c"),
    VersionRule(r"\bSQL_MACRO\s*\(", "SQL Macro", "19c", note="Backported to 19.6; verify the patch level."),
    VersionRule(r"\bPOLYMORPHIC\s+TABLE\s+FUNCTION\b|\bPTF\b", "Polymorphic table function", "18c"),
    VersionRule(r"\bCREATE\s+PRIVATE\s+TEMPORARY\s+TABLE\b|\bORA\$PTT_", "Private temporary table", "18c"),
    VersionRule(r"\bLISTAGG\b[\s\S]{0,80}?\bON\s+OVERFLOW\b", "LISTAGG ON OVERFLOW", "12.2"),
    VersionRule(r"\bFETCH\s+(?:FIRST|NEXT)\b[\s\S]{0,40}?\bROWS?\s+(?:ONLY|WITH\s+TIES)\b",
                "Row limiting clause", "12.1"),
    VersionRule(r"\bGENERATED\s+(?:ALWAYS|BY\s+DEFAULT)\s+.*?\bAS\s+IDENTITY\b", "Identity column", "12.1"),
    VersionRule(r"\bDEFAULT\s+ON\s+NULL\b", "DEFAULT ON NULL", "12.1"),
    VersionRule(r"\bWITH\s+FUNCTION\b", "PL/SQL function in the WITH clause", "12.1"),
    VersionRule(r"\b(?:CROSS|OUTER)\s+APPLY\b", "CROSS/OUTER APPLY", "12.1"),
    VersionRule(r"\bAPPROX_COUNT_DISTINCT\s*\(", "APPROX_COUNT_DISTINCT", "12.1"),
    VersionRule(r"\bMATCH_RECOGNIZE\b", "MATCH_RECOGNIZE pattern matching", "12.1"),
    VersionRule(r"\bJSON_TABLE\s*\(|\bJSON_VALUE\s*\(|\bJSON_QUERY\s*\(", "Native JSON functions", "12.1"),
    VersionRule(r"\bDBMS_SQL_MONITOR\.", "DBMS_SQL_MONITOR package", "12.1"),
    VersionRule(r"\bLISTAGG\s*\(", "LISTAGG", "11.2"),
    VersionRule(r"\bRESULT_CACHE\b", "Function result cache", "11.1"),
    VersionRule(r"\bCOMPOUND\s+TRIGGER\b", "Compound trigger", "11.1"),
    VersionRule(r"\bSIMPLE_INTEGER\b", "SIMPLE_INTEGER", "11.1"),
    VersionRule(r"\bPIVOT\s*\(|\bUNPIVOT\s*\(", "PIVOT / UNPIVOT", "11.1"),
]

#: Constructs to move away from, with the release that deprecated them.
DEPRECATED: List[VersionRule] = [
    VersionRule(r"\bLONG\s+RAW\b", "LONG RAW datatype", "", deprecated_in="8i",
                note="Use BLOB. LONG RAW is retained only for backward compatibility."),
    VersionRule(r"^\s*\w+\s+LONG\s*(?:,|\)|NOT\s+NULL|DEFAULT)", "LONG datatype", "", deprecated_in="8i",
                note="Use CLOB."),
    VersionRule(r"/\*\+[^*]*\bRULE\b[^*]*\*/", "RULE hint", "", deprecated_in="10g", removed_in="10g",
                note="The rule-based optimizer no longer exists; this hint is ignored or harmful."),
    VersionRule(r"\bDBMS_JOB\.", "DBMS_JOB package", "", deprecated_in="19c",
                note="Use DBMS_SCHEDULER. DBMS_JOB jobs are migrated automatically on upgrade to 19c."),
    VersionRule(r"\bDBMS_SQLTUNE\.REPORT_SQL_MONITOR\b", "DBMS_SQLTUNE.REPORT_SQL_MONITOR", "",
                deprecated_in="12.1",
                note="Use DBMS_SQL_MONITOR.REPORT_SQL_MONITOR on 12.1 and above."),
    VersionRule(r"\bUTL_FILE\.FOPEN\s*\(\s*'", "UTL_FILE with a literal path", "", deprecated_in="9i",
                note="Use a directory object; literal paths depend on UTL_FILE_DIR, removed in 18c."),
    VersionRule(r"\bAUDIT\s+\w+\s+BY\s+", "Traditional auditing", "", deprecated_in="21c",
                note="Use Unified Auditing."),
]


@dataclass
class VersionFinding:
    severity: str           # ERROR (exceeds target) | WARNING (deprecated) | INFO
    feature: str
    file: str
    line: int
    snippet: str
    requires: str = ""
    target: str = ""
    note: str = ""


@dataclass
class LintResult:
    target: str
    findings: List[VersionFinding] = field(default_factory=list)
    files_scanned: int = 0
    highest_requirement: str = ""

    @property
    def errors(self) -> List[VersionFinding]:
        return [f for f in self.findings if f.severity == "ERROR"]


# ---------------------------------------------------------------------------

_LINE_COMMENT_RE = re.compile(r"--[^\n]*")
_BLOCK_COMMENT_RE = re.compile(r"/\*(?!\+).*?\*/", re.DOTALL)   # keep hints


def _strip_prose(source: str) -> str:
    """Blank comments but keep optimizer hints, which are code."""
    def blank(match: re.Match) -> str:
        return re.sub(r"[^\n]", " ", match.group(0))
    return _LINE_COMMENT_RE.sub(blank, _BLOCK_COMMENT_RE.sub(blank, source))


def lint_repository(
    root: str | Path,
    target: str = "19c",
    extensions: Sequence[str] = CODE_EXTENSIONS,
    exclude_dirs: Iterable[str] = DEFAULT_EXCLUDES,
) -> LintResult:
    result = LintResult(target=target)
    target_version = parse_version(target)
    highest: Optional[Tuple[int, int]] = None

    for relative, raw in iter_sources(root, extensions, exclude_dirs):
        result.files_scanned += 1
        source = _strip_prose(raw)
        lines = source.splitlines()

        for rule in RULES:
            for match in re.finditer(rule.pattern, source, re.IGNORECASE | re.MULTILINE):
                line_no = source[: match.start()].count("\n") + 1
                required = parse_version(rule.min_version)
                if required and (highest is None or required > highest):
                    highest = required
                exceeds = bool(target_version and required and required > target_version)
                result.findings.append(
                    VersionFinding(
                        severity="ERROR" if exceeds else "INFO",
                        feature=rule.feature,
                        file=relative,
                        line=line_no,
                        snippet=_snippet(lines, line_no),
                        requires=rule.min_version,
                        target=target,
                        note=rule.note,
                    )
                )

        for rule in DEPRECATED:
            for match in re.finditer(rule.pattern, source, re.IGNORECASE | re.MULTILINE):
                line_no = source[: match.start()].count("\n") + 1
                result.findings.append(
                    VersionFinding(
                        severity="WARNING",
                        feature=rule.feature,
                        file=relative,
                        line=line_no,
                        snippet=_snippet(lines, line_no),
                        requires="",
                        target=target,
                        note=(
                            f"Deprecated in {rule.deprecated_in}"
                            + (f", removed in {rule.removed_in}" if rule.removed_in else "")
                            + (f". {rule.note}" if rule.note else "")
                        ),
                    )
                )

    if highest:
        result.highest_requirement = f"{highest[0]}.{highest[1]}"
    result.findings.sort(key=lambda f: ({"ERROR": 0, "WARNING": 1, "INFO": 2}[f.severity], f.file, f.line))
    return result


def _snippet(lines: List[str], line_no: int) -> str:
    if 0 < line_no <= len(lines):
        return lines[line_no - 1].strip()[:150]
    return ""


def summarize(result: LintResult) -> str:
    out: List[str] = ["# Oracle Version Compatibility Lint", ""]
    out.append(f"- Declared target: **{result.target}**")
    out.append(f"- Files scanned: {result.files_scanned}")
    if result.highest_requirement:
        out.append(f"- Highest version feature detected: **{result.highest_requirement}**")
    out.append("")

    if result.errors:
        out.append(f"## {len(result.errors)} feature(s) exceed the declared target")
        out.append("")
        out.append("| Feature | Requires | Location | Code |")
        out.append("|---|---|---|---|")
        for f in result.errors:
            out.append(f"| {f.feature} | **{f.requires}** | `{f.file}:{f.line}` | `{f.snippet}` |")
        out.append("")
        out.append(
            f"> These will not compile on {result.target}. Either raise the target or "
            "rewrite using constructs available in it — and state the minimum version "
            "alongside the recommendation, as the change record requires."
        )
        out.append("")

    warnings = [f for f in result.findings if f.severity == "WARNING"]
    if warnings:
        out.append(f"## {len(warnings)} deprecated construct(s)")
        out.append("")
        out.append("| Construct | Location | Guidance |")
        out.append("|---|---|---|")
        for f in warnings:
            out.append(f"| {f.feature} | `{f.file}:{f.line}` | {f.note} |")
        out.append("")

    infos = [f for f in result.findings if f.severity == "INFO"]
    if infos:
        out.append(f"## {len(infos)} version-gated feature(s) within the target")
        out.append("")
        out.append("| Feature | Requires | Location |")
        out.append("|---|---|---|")
        for f in infos:
            out.append(f"| {f.feature} | {f.requires} | `{f.file}:{f.line}` |")
        out.append("")
        out.append(
            "> These are compatible with the declared target but constrain any "
            "*downgrade* or backport. Record the minimum version in the change record."
        )
        out.append("")

    if not result.findings:
        out.append("No version-gated or deprecated constructs detected.")
        out.append("")
    out.append(
        "*The rule set is deliberately high-confidence and therefore incomplete. "
        "It reduces the chance of shipping the wrong syntax; it does not replace "
        "testing against the target release.*"
    )
    return "\n".join(out)
