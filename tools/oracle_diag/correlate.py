"""Top SQL -> repository code correlation — Section 17.7.

The highest-value part of the AWR feature: turning a `SQL_ID` into
``package.procedure`` at ``file:line``. Three matching tiers, each reported
with its method so a reader can tell proof from resemblance:

======================  ==========  =====================================
Method                  Confidence  Basis
======================  ==========  =====================================
``sql_id-exact``        HIGH        Oracle's own SQL_ID recomputed from the
                                    repository text — a cryptographic match,
                                    not a guess.
``normalized-text``     MEDIUM      Whitespace/case/literal-normalised text
                                    equality.
``shingle-similarity``  LOW         Token-shingle Jaccard above threshold;
                                    a *candidate*, to be confirmed by a human.
======================  ==========  =====================================

SQL that cannot be matched is reported, never silently dropped, and Oracle
recursive/internal SQL is excluded from application recommendations.
"""

from __future__ import annotations

import hashlib
import re
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .model import AwrReport, TopSqlRow

CODE_EXTENSIONS = (".sql", ".pks", ".pkb", ".prc", ".fnc", ".trg", ".typ", ".vw", ".pls")

SHINGLE_SIZE = 5
SIMILARITY_THRESHOLD = 0.55

_ALPHABET = "0123456789abcdfghjkmnpqrstuvwxyz"

# Oracle-internal / recursive SQL: never an application recommendation.
_RECURSIVE_MARKERS = (
    r"\bOBJ\$", r"\bTAB\$", r"\bCOL\$", r"\bUSER\$", r"\bSEG\$", r"\bIND\$",
    r"\bHIST_HEAD\$", r"\bSYS\.", r"\bWRI\$_", r"\bWRH\$_", r"\bWRM\$_",
    r"/\* SQL Analyze", r"/\* DS_SVC", r"\bDBMS_STATS\b", r"\bSYS_FBA_",
    r"^\s*BEGIN\s+dbms_", r"\baudsys\b",
)
_RECURSIVE_RE = re.compile("|".join(_RECURSIVE_MARKERS), re.IGNORECASE)

_STRING_LITERAL_RE = re.compile(r"'(?:[^']|'')*'")
_NUMBER_RE = re.compile(r"(?<![\w.])\d+(\.\d+)?(?![\w.])")
_BIND_RE = re.compile(r":[A-Za-z_][\w$#]*|:\d+")
_COMMENT_BLOCK_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_COMMENT_LINE_RE = re.compile(r"--[^\n]*")
_TOKEN_RE = re.compile(r"[A-Za-z_][\w$#]*|[(),;=<>+\-*/|]{1,2}")

_STATEMENT_START_RE = re.compile(
    r"\b(SELECT|INSERT|UPDATE|DELETE|MERGE)\b", re.IGNORECASE
)
# Top-level object: only a CREATE line resets the owning-object stack, so a
# bare "PROCEDURE x" inside a package body is treated as a nested subprogram.
_UNIT_RE = re.compile(
    r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(?:EDITIONABLE\s+|NONEDITIONABLE\s+)?"
    r"(PACKAGE\s+BODY|PACKAGE|PROCEDURE|FUNCTION|TRIGGER|TYPE\s+BODY|TYPE|VIEW)\s+"
    r"(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?",
    re.IGNORECASE,
)
_SUBUNIT_RE = re.compile(
    r"^\s*(PROCEDURE|FUNCTION)\s+\"?([\w$#]+)\"?", re.IGNORECASE
)


# ---------------------------------------------------------------------------
# Oracle SQL_ID
# ---------------------------------------------------------------------------

def compute_sql_id(sql_text: str) -> str:
    """Recompute Oracle's SQL_ID for a statement.

    SQL_ID is a base-32 rendering of the second half of
    ``MD5(sql_text || CHR(0))``: bytes 8-11 and 12-15 are each read as
    little-endian 32-bit words, then combined as ``(word2 << 32) | word3``.
    This reproduces the database's own value — verified against Oracle's
    published pairs in ``tests/test_correlation.py`` — so an exact match is
    proof that the repository text *is* the statement AWR reported, which is
    what Section 33 demands before claiming a correlation.
    """
    digest = hashlib.md5(sql_text.encode("utf-8") + b"\x00").digest()
    high, low = struct.unpack("<II", digest[8:16])
    value = (high << 32) | low
    if value == 0:
        return "0" * 13
    out: List[str] = []
    while value:
        out.append(_ALPHABET[value % 32])
        value //= 32
    return "".join(reversed(out))


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

def normalize_sql(sql: str) -> str:
    """Collapse a statement to a comparable shape.

    Removes comments, folds case and whitespace, and replaces literals and
    bind names with placeholders so that ``WHERE id = 42`` and
    ``WHERE ID = :b1`` compare equal.
    """
    text = _COMMENT_BLOCK_RE.sub(" ", sql)
    text = _COMMENT_LINE_RE.sub(" ", text)
    text = _STRING_LITERAL_RE.sub("'#'", text)
    text = _BIND_RE.sub("#", text)
    text = _NUMBER_RE.sub("#", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([(),;])\s*", r"\1", text)
    return text.strip().rstrip(";").upper()


def fingerprint(sql: str) -> str:
    return hashlib.sha1(normalize_sql(sql).encode("utf-8")).hexdigest()


def _tokens(sql: str) -> List[str]:
    return _TOKEN_RE.findall(normalize_sql(sql))


def _shingles(sql: str, size: int = SHINGLE_SIZE) -> set:
    tokens = _tokens(sql)
    if len(tokens) < size:
        return {" ".join(tokens)} if tokens else set()
    return {" ".join(tokens[i: i + size]) for i in range(len(tokens) - size + 1)}


def similarity(a: str, b: str) -> float:
    left, right = _shingles(a), _shingles(b)
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def is_recursive_sql(sql: str) -> bool:
    return bool(_RECURSIVE_RE.search(sql or ""))


# ---------------------------------------------------------------------------
# Repository index
# ---------------------------------------------------------------------------

@dataclass
class CodeStatement:
    file: str
    line: int
    owning_object: str
    text: str
    normalized: str
    sql_id: str


@dataclass
class RepoIndex:
    statements: List[CodeStatement]
    by_sql_id: Dict[str, CodeStatement]
    by_normalized: Dict[str, CodeStatement]
    files_indexed: int
    dynamic_sql_sites: List[Tuple[str, int, str]]

    def stats(self) -> Dict[str, int]:
        return {
            "files_indexed": self.files_indexed,
            "statements_indexed": len(self.statements),
            "dynamic_sql_sites": len(self.dynamic_sql_sites),
        }


DEFAULT_EXCLUDES = (".git", "node_modules", ".venv", "__pycache__", "tools")


def iter_sources(
    root: str | Path,
    extensions: Sequence[str] = CODE_EXTENSIONS,
    exclude_dirs: Iterable[str] = DEFAULT_EXCLUDES,
):
    """Yield ``(relative_path, source_text)`` for every Oracle source file.

    Shared by the correlation index, the security scanner, the dependency graph
    and the version linter so they all agree on what "the repository" means.
    """
    root_path = Path(root)
    excluded = set(exclude_dirs)
    for path in sorted(root_path.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        relative = path.relative_to(root_path)
        if any(part in excluded for part in relative.parts[:-1]):
            continue
        try:
            yield str(relative).replace("\\", "/"), path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue


def build_repo_index(
    root: str | Path,
    extensions: Sequence[str] = CODE_EXTENSIONS,
    exclude_dirs: Iterable[str] = DEFAULT_EXCLUDES,
) -> RepoIndex:
    """Index every SQL statement embedded in the repository's Oracle sources."""
    root_path = Path(root)
    excluded = set(exclude_dirs)
    statements: List[CodeStatement] = []
    dynamic_sites: List[Tuple[str, int, str]] = []
    files = 0

    for path in sorted(root_path.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        # Exclusions apply to directories *inside* the repository, so a root
        # path that happens to contain an excluded name still indexes.
        if any(part in excluded for part in path.relative_to(root_path).parts[:-1]):
            continue
        files += 1
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        relative = str(path.relative_to(root_path)).replace("\\", "/")
        statements.extend(_extract_statements(source, relative))
        dynamic_sites.extend(_find_dynamic_sql(source, relative))

    by_sql_id: Dict[str, CodeStatement] = {}
    by_normalized: Dict[str, CodeStatement] = {}
    for statement in statements:
        by_sql_id.setdefault(statement.sql_id, statement)
        by_normalized.setdefault(statement.normalized, statement)
    return RepoIndex(statements, by_sql_id, by_normalized, files, dynamic_sites)


def _extract_statements(source: str, relative_path: str) -> List[CodeStatement]:
    """Pull candidate SQL statements out of a SQL/PLSQL source file.

    Deliberately simple and line-anchored: the goal is a *citable line number*
    for a human to open, not a full PL/SQL parse.
    """
    lines = source.splitlines()
    owner_stack: List[str] = []
    results: List[CodeStatement] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        unit = _UNIT_RE.match(line)
        if unit:
            _kind, _schema, name = unit.groups()
            owner_stack = [name.upper()]
        else:
            sub = _SUBUNIT_RE.match(line)
            if sub:
                base = owner_stack[0] if owner_stack else ""
                owner_stack = [base, sub.group(2).upper()] if base else [sub.group(2).upper()]

        if _STATEMENT_START_RE.search(line) and not line.lstrip().startswith("--"):
            block, consumed = _collect_statement(lines, i)
            if block and len(_tokens(block)) >= 6:
                results.append(
                    CodeStatement(
                        file=relative_path,
                        line=i + 1,
                        owning_object=".".join(owner_stack) if owner_stack else "",
                        text=block,
                        normalized=normalize_sql(block),
                        sql_id=compute_sql_id(block.strip().rstrip(";")),
                    )
                )
                i += max(consumed, 1)
                continue
        i += 1
    return results


def _collect_statement(lines: List[str], start: int, max_lines: int = 60) -> Tuple[str, int]:
    """Collect lines from ``start`` until the statement terminator."""
    collected: List[str] = []
    for offset in range(0, min(max_lines, len(lines) - start)):
        raw = lines[start + offset]
        stripped = _COMMENT_LINE_RE.sub("", raw)
        collected.append(stripped)
        if ";" in stripped:
            joined = " ".join(collected)
            return joined[: joined.index(";") + 1], offset + 1
    return " ".join(collected), len(collected)


_DYNAMIC_RE = re.compile(r"EXECUTE\s+IMMEDIATE|DBMS_SQL\.(PARSE|OPEN_CURSOR)", re.IGNORECASE)


def _find_dynamic_sql(source: str, relative_path: str) -> List[Tuple[str, int, str]]:
    sites = []
    for number, line in enumerate(source.splitlines(), start=1):
        if _DYNAMIC_RE.search(line):
            sites.append((relative_path, number, line.strip()[:120]))
    return sites


# ---------------------------------------------------------------------------
# Correlation
# ---------------------------------------------------------------------------

@dataclass
class CorrelationResult:
    matched: List[TopSqlRow]
    unmatched: List[TopSqlRow]
    recursive: List[TopSqlRow]
    index_stats: Dict[str, int]

    def summary(self) -> str:
        return (
            f"{len(self.matched)} matched, {len(self.unmatched)} unmatched, "
            f"{len(self.recursive)} Oracle-internal (excluded)"
        )


def correlate(report: AwrReport, index: RepoIndex, limit: int = 25) -> CorrelationResult:
    """Attach repository locations to the report's top SQL."""
    from .dbtime import rank_top_sql  # local import: avoids a cycle

    matched: List[TopSqlRow] = []
    unmatched: List[TopSqlRow] = []
    recursive: List[TopSqlRow] = []

    for row in rank_top_sql(report, limit=limit):
        text = report.sql_text.get(row.sql_id) or row.sql_text
        if not text:
            row.match_method = None
            unmatched.append(row)
            continue
        if is_recursive_sql(text):
            row.is_recursive_sql = True
            recursive.append(row)
            continue

        statement = index.by_sql_id.get(row.sql_id)
        if statement:
            _attach(row, statement, "sql_id-exact", 1.0)
            matched.append(row)
            continue

        statement = index.by_normalized.get(normalize_sql(text))
        if statement:
            _attach(row, statement, "normalized-text", 0.9)
            matched.append(row)
            continue

        best, score = _best_similarity(text, index)
        if best and score >= SIMILARITY_THRESHOLD:
            _attach(row, best, "shingle-similarity", score)
            matched.append(row)
        else:
            unmatched.append(row)

    return CorrelationResult(matched, unmatched, recursive, index.stats())


def _attach(row: TopSqlRow, statement: CodeStatement, method: str, score: float) -> None:
    row.repo_file = statement.file
    row.repo_line = statement.line
    row.repo_object = statement.owning_object
    row.match_method = method
    row.match_score = round(score, 3)


def _best_similarity(text: str, index: RepoIndex) -> Tuple[Optional[CodeStatement], float]:
    best: Optional[CodeStatement] = None
    best_score = 0.0
    target = _shingles(text)
    if not target:
        return None, 0.0
    for statement in index.statements:
        candidate = _shingles(statement.text)
        if not candidate:
            continue
        score = len(target & candidate) / len(target | candidate)
        if score > best_score:
            best, best_score = statement, score
    return best, best_score


def match_confidence(method: Optional[str]) -> str:
    return {
        "sql_id-exact": "HIGH",
        "normalized-text": "MEDIUM",
        "shingle-similarity": "LOW",
    }.get(method or "", "LOW")


def unmatched_explanation(row: TopSqlRow, index: RepoIndex) -> str:
    """Say *why* a statement could not be traced, rather than omitting it."""
    text = row.sql_text
    if not text:
        return "SQL text not present in the supplied AWR report (Complete List of SQL Text missing or truncated)."
    if index.dynamic_sql_sites:
        return (
            "No static match. The repository builds SQL dynamically at "
            f"{len(index.dynamic_sql_sites)} site(s) (EXECUTE IMMEDIATE / DBMS_SQL); this "
            "statement may be constructed at runtime — review those sites manually."
        )
    return (
        "No static match in the repository — likely ORM-generated, ad-hoc, or owned by "
        "another codebase."
    )
