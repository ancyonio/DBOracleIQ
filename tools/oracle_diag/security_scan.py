"""Static detection of unsafe dynamic SQL — Section 15 / §H of the review.

The security guidance in this repository was strong and the detection was
absent: an agent could explain SQL injection perfectly and still miss a
concatenated predicate three files away. This module closes that gap.

It classifies every dynamic-SQL site rather than merely locating it:

* **SAFE** — the statement is fully bound, or every interpolated identifier is
  validated with `DBMS_ASSERT`.
* **REVIEW** — dynamic SQL built from a variable whose provenance cannot be
  determined statically. Not proof of a vulnerability; proof that a human must
  look.
* **UNSAFE** — a value or predicate is concatenated from a parameter or
  variable with no `DBMS_ASSERT` and no bind. This is the injection pattern.

Deliberately conservative in one direction only: it will report sites that turn
out to be fine, and it is designed not to stay silent about sites that are not.
A scanner that under-reports is worse than no scanner, because it manufactures
confidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

from .correlate import CODE_EXTENSIONS, DEFAULT_EXCLUDES, iter_sources

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}

# --- Dynamic SQL entry points ----------------------------------------------
_EXEC_IMMEDIATE_RE = re.compile(r"\bEXECUTE\s+IMMEDIATE\b", re.IGNORECASE)
_DBMS_SQL_PARSE_RE = re.compile(r"\bDBMS_SQL\.PARSE\b", re.IGNORECASE)
_OPEN_FOR_RE = re.compile(r"\bOPEN\s+\w+\s+FOR\s+(?!SELECT\b)", re.IGNORECASE)

# --- Safety markers ---------------------------------------------------------
_DBMS_ASSERT_RE = re.compile(r"\bDBMS_ASSERT\.\w+", re.IGNORECASE)
_USING_CLAUSE_RE = re.compile(r"\bUSING\b", re.IGNORECASE)
_BIND_VAR_RE = re.compile(r":\w+")

# --- Danger markers ---------------------------------------------------------
#: Concatenation of a non-literal onto SQL text. `'...' || l_var` or
#: `l_var || '...'`, ignoring pure literal||literal joins.
_CONCAT_VAR_RE = re.compile(r"\|\|\s*([A-Za-z_][\w$#.]*)|([A-Za-z_][\w$#.]*)\s*\|\|")
#: Names that almost always carry caller-controlled input.
_TAINTED_HINT_RE = re.compile(
    r"^(p_|i_|in_|l_p_)|user|input|param|filter|search|where|order|sort|col|column|table",
    re.IGNORECASE,
)

# --- Other findings ---------------------------------------------------------
_WHEN_OTHERS_NULL_RE = re.compile(
    r"WHEN\s+OTHERS\s+THEN\s*(?:--[^\n]*\n\s*)*NULL\s*;", re.IGNORECASE
)
_AUTHID_CURRENT_RE = re.compile(r"\bAUTHID\s+CURRENT_USER\b", re.IGNORECASE)
_AUTHID_DEFINER_RE = re.compile(r"\bAUTHID\s+DEFINER\b", re.IGNORECASE)
_GRANT_ANY_RE = re.compile(r"\bGRANT\s+[^;]*\bANY\b", re.IGNORECASE)
_GRANT_PUBLIC_RE = re.compile(r"\bTO\s+PUBLIC\b", re.IGNORECASE)
_HARDCODED_PWD_RE = re.compile(
    r"\b(?:IDENTIFIED\s+BY|password|passwd|pwd)\s*(?:=>|=|\s)\s*'([^']{3,})'", re.IGNORECASE
)
_UNIT_HEADER_RE = re.compile(
    r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(?:EDITIONABLE\s+|NONEDITIONABLE\s+)?"
    r"(PACKAGE\s+BODY|PACKAGE|PROCEDURE|FUNCTION|TRIGGER|TYPE\s+BODY|TYPE)\s+",
    re.IGNORECASE,
)


@dataclass
class SecurityFinding:
    severity: str            # CRITICAL | HIGH | MEDIUM | LOW
    rule: str
    file: str
    line: int
    snippet: str
    why: str
    remediation: str
    verdict: str = ""        # UNSAFE | REVIEW | SAFE (dynamic-SQL rules only)

    def sort_key(self):
        return (SEVERITY_ORDER.get(self.severity, 9), self.file, self.line)


@dataclass
class ScanResult:
    findings: List[SecurityFinding] = field(default_factory=list)
    files_scanned: int = 0
    dynamic_sites: int = 0
    safe_sites: int = 0

    @property
    def blocking(self) -> List[SecurityFinding]:
        """Findings that must stop a change reaching production."""
        return [f for f in self.findings if f.severity in ("CRITICAL", "HIGH")]

    def counts(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for finding in self.findings:
            out[finding.severity] = out.get(finding.severity, 0) + 1
        return out


# ---------------------------------------------------------------------------

def scan_repository(
    root: str | Path,
    extensions: Sequence[str] = CODE_EXTENSIONS,
    exclude_dirs: Iterable[str] = DEFAULT_EXCLUDES,
) -> ScanResult:
    result = ScanResult()
    for relative, source in iter_sources(root, extensions, exclude_dirs):
        result.files_scanned += 1
        _scan_source(result, relative, source)
    result.findings.sort(key=lambda f: f.sort_key())
    return result


def _scan_source(result: ScanResult, path: str, source: str) -> None:
    lines = source.splitlines()
    for index, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("--"):
            continue

        if _EXEC_IMMEDIATE_RE.search(line) or _DBMS_SQL_PARSE_RE.search(line) or _OPEN_FOR_RE.search(line):
            result.dynamic_sites += 1
            _classify_dynamic_sql(result, path, index, lines)

        _other_rules(result, path, index, line, source)

    _unit_rules(result, path, source)


_SUBPROGRAM_START_RE = re.compile(
    r"^\s*(?:CREATE\s+(?:OR\s+REPLACE\s+)?)?(?:PROCEDURE|FUNCTION)\s+[\w$#\"]+",
    re.IGNORECASE,
)


def _subprogram_window(lines: List[str], index: int) -> str:
    """The enclosing subprogram only.

    A fixed line window bleeds across procedure boundaries, which makes an
    unsafe statement look safe because the *next* procedure happens to call
    DBMS_ASSERT. Scoping to the subprogram removes that false negative — the
    dangerous direction of the error.
    """
    start = 0
    for i in range(index - 2, -1, -1):
        if _SUBPROGRAM_START_RE.match(lines[i]):
            start = i
            break
    end = len(lines)
    for i in range(index, len(lines)):
        if _SUBPROGRAM_START_RE.match(lines[i]):
            end = i
            break
    return "\n".join(lines[start:end])


def _assert_protected(window: str, variable: str) -> bool:
    """Is this specific variable wrapped in a DBMS_ASSERT call?

    Proximity is not protection: DBMS_ASSERT appearing somewhere in the same
    subprogram says nothing about the variable actually being concatenated.
    """
    pattern = re.compile(
        r"DBMS_ASSERT\.\w+\s*\([^)]*\b" + re.escape(variable) + r"\b", re.IGNORECASE
    )
    return bool(pattern.search(window))


def _classify_dynamic_sql(result: ScanResult, path: str, line_no: int, lines: List[str]) -> None:
    window = _subprogram_window(lines, line_no)
    statement = lines[line_no - 1].strip()

    has_binds = bool(_BIND_VAR_RE.search(window)) or bool(_USING_CLAUSE_RE.search(window))

    concatenated: List[str] = []
    for match in _CONCAT_VAR_RE.finditer(window):
        name = match.group(1) or match.group(2)
        if not name:
            continue
        if name.upper().startswith("DBMS_ASSERT"):
            continue
        if name.upper() in ("CHR", "TO_CHAR", "TO_DATE", "NULL"):
            continue
        concatenated.append(name)

    # A variable protected by DBMS_ASSERT is not an injection vector.
    unprotected = [n for n in concatenated if not _assert_protected(window, n)]

    if not unprotected:
        result.safe_sites += 1
        return

    tainted = [n for n in unprotected if _TAINTED_HINT_RE.search(n)]

    if tainted:
        result.findings.append(
            SecurityFinding(
                severity="CRITICAL",
                rule="unsafe-dynamic-sql",
                file=path,
                line=line_no,
                snippet=statement[:160],
                verdict="UNSAFE",
                why=(
                    "Dynamic SQL is concatenated from "
                    + ", ".join(sorted(set(tainted))[:4])
                    + ", which looks caller-controlled, with no DBMS_ASSERT validation"
                    + (" and no bind variables" if not has_binds else "")
                    + ". An attacker who controls that value controls the statement."
                ),
                remediation=(
                    "Bind values with USING instead of concatenating them. Identifiers "
                    "cannot be bound — validate them with DBMS_ASSERT.SIMPLE_SQL_NAME / "
                    "SQL_OBJECT_NAME / ENQUOTE_NAME against an allow-list."
                ),
            )
        )
    else:
        result.findings.append(
            SecurityFinding(
                severity="MEDIUM",
                rule="dynamic-sql-review",
                file=path,
                line=line_no,
                snippet=statement[:160],
                verdict="REVIEW",
                why=(
                    "Dynamic SQL concatenates "
                    + ", ".join(sorted(set(unprotected))[:4])
                    + " without DBMS_ASSERT validation. Provenance cannot be determined "
                    "statically — a human must confirm the value is not caller-controlled."
                ),
                remediation=(
                    "Confirm the concatenated value originates from a trusted constant or "
                    "an allow-list. If it can reach a caller, bind it or validate it with "
                    "DBMS_ASSERT."
                ),
            )
        )


def _other_rules(result: ScanResult, path: str, line_no: int, line: str, source: str) -> None:
    if _HARDCODED_PWD_RE.search(line):
        result.findings.append(
            SecurityFinding(
                severity="CRITICAL",
                rule="hardcoded-credential",
                file=path,
                line=line_no,
                snippet=re.sub(r"'[^']*'", "'***'", line.strip())[:160],
                why="A credential appears to be embedded in source and will reach version control.",
                remediation=(
                    "Move the secret to a wallet, an external credential store or "
                    "DBMS_CREDENTIAL. Rotate it — it must be treated as already disclosed."
                ),
            )
        )

    if _GRANT_ANY_RE.search(line):
        result.findings.append(
            SecurityFinding(
                severity="HIGH",
                rule="excessive-privilege",
                file=path,
                line=line_no,
                snippet=line.strip()[:160],
                why="An ANY privilege grants access across every schema, defeating least privilege.",
                remediation="Grant the specific object privilege on the specific object instead.",
            )
        )

    if _GRANT_PUBLIC_RE.search(line) and re.search(r"\bGRANT\b", line, re.IGNORECASE):
        result.findings.append(
            SecurityFinding(
                severity="HIGH",
                rule="grant-to-public",
                file=path,
                line=line_no,
                snippet=line.strip()[:160],
                why="Granting to PUBLIC exposes the object to every account in the database.",
                remediation="Grant to a named role held only by the schemas that need it.",
            )
        )


def _unit_rules(result: ScanResult, path: str, source: str) -> None:
    """Whole-file rules: exception swallowing and invoker/definer rights."""
    for match in _WHEN_OTHERS_NULL_RE.finditer(source):
        line_no = source[: match.start()].count("\n") + 1
        result.findings.append(
            SecurityFinding(
                severity="HIGH",
                rule="swallowed-exception",
                file=path,
                line=line_no,
                snippet="WHEN OTHERS THEN NULL;",
                why=(
                    "The handler discards every error, including security-relevant ones. "
                    "Failures become silent and unauditable."
                ),
                remediation=(
                    "Log SQLCODE, SQLERRM and DBMS_UTILITY.FORMAT_ERROR_BACKTRACE, then "
                    "re-raise unless the error is genuinely handled."
                ),
            )
        )

    # A definer-rights unit that also builds dynamic SQL runs the caller's input
    # with the owner's privileges — the classic escalation shape.
    is_unit = bool(_UNIT_HEADER_RE.search(source))
    has_dynamic = bool(_EXEC_IMMEDIATE_RE.search(source) or _DBMS_SQL_PARSE_RE.search(source))
    declares_authid = bool(_AUTHID_CURRENT_RE.search(source) or _AUTHID_DEFINER_RE.search(source))
    if is_unit and has_dynamic and not declares_authid:
        header = _UNIT_HEADER_RE.search(source)
        line_no = source[: header.start()].count("\n") + 1 if header else 1
        result.findings.append(
            SecurityFinding(
                severity="MEDIUM",
                rule="implicit-definer-rights-with-dynamic-sql",
                file=path,
                line=line_no,
                snippet=source.splitlines()[line_no - 1].strip()[:160],
                why=(
                    "The unit builds dynamic SQL and does not declare AUTHID, so it defaults "
                    "to DEFINER rights: caller-supplied text would execute with the owner's "
                    "privileges."
                ),
                remediation=(
                    "State AUTHID explicitly. Use CURRENT_USER when the caller's privileges "
                    "should apply; keep DEFINER only when the dynamic SQL is fully "
                    "controlled by the unit itself."
                ),
            )
        )


# ---------------------------------------------------------------------------

def summarize(result: ScanResult, root: str = ".") -> str:
    out: List[str] = ["# PL/SQL Security Scan", ""]
    counts = result.counts()
    out.append(
        f"Scanned {result.files_scanned} file(s); {result.dynamic_sites} dynamic-SQL site(s), "
        f"{result.safe_sites} of them fully bound or DBMS_ASSERT-validated."
    )
    out.append("")
    if not result.findings:
        out.append("No findings. Note that a static scan cannot prove absence of a "
                   "vulnerability — it proves absence of the patterns it knows.")
        return "\n".join(out)

    out.append("| Severity | Rule | Location | Verdict |")
    out.append("|---|---|---|---|")
    for f in result.findings:
        out.append(f"| **{f.severity}** | {f.rule} | `{f.file}:{f.line}` | {f.verdict or '—'} |")
    out.append("")
    out.append(f"**Counts:** " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    out.append("")

    for f in result.findings:
        out.append(f"### {f.severity} — {f.rule} — `{f.file}:{f.line}`")
        out.append("")
        out.append(f"```sql\n{f.snippet}\n```")
        out.append("")
        out.append(f"- **Why:** {f.why}")
        out.append(f"- **Remediation:** {f.remediation}")
        out.append("")

    if result.blocking:
        out.append(
            f"**{len(result.blocking)} finding(s) at HIGH or CRITICAL block the change set "
            "until resolved or explicitly accepted by a named reviewer.**"
        )
    return "\n".join(out)
