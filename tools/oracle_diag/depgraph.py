"""Repository object dependency graph — Section 28.

The correlation index answers "which file contains this statement?". It cannot
answer "what breaks if I change this table?", and that question is the one
standing between a recommendation and a safe change.

This module builds the object graph the specification asks for — tables, views,
packages, procedures, functions, triggers, types, indexes, constraints,
materialized views, sequences, synonyms and database links — and the edges
between them, so blast radius is computed rather than guessed.

It is a *static* graph built from the repository, not from the data dictionary.
It therefore sees what the code says and not what the database contains: an
object created outside version control is invisible here, and that limitation
is reported rather than hidden.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .correlate import CODE_EXTENSIONS, DEFAULT_EXCLUDES, iter_sources

OBJECT_KINDS = (
    "TABLE", "VIEW", "MATERIALIZED VIEW", "PACKAGE", "PACKAGE BODY", "PROCEDURE",
    "FUNCTION", "TRIGGER", "TYPE", "TYPE BODY", "INDEX", "SEQUENCE", "SYNONYM",
    "DATABASE LINK",
)

_CREATE_RE = re.compile(
    r"\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:EDITIONABLE\s+|NONEDITIONABLE\s+)?"
    r"(?:GLOBAL\s+TEMPORARY\s+|PRIVATE\s+TEMPORARY\s+|UNIQUE\s+|BITMAP\s+|PUBLIC\s+)?"
    r"(MATERIALIZED\s+VIEW\s+LOG|MATERIALIZED\s+VIEW|PACKAGE\s+BODY|TYPE\s+BODY|"
    r"DATABASE\s+LINK|TABLE|VIEW|PACKAGE|PROCEDURE|FUNCTION|TRIGGER|TYPE|INDEX|"
    r"SEQUENCE|SYNONYM)\s+"
    r"(?:ON\s+)?(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?",
    re.IGNORECASE,
)

_LINE_COMMENT_RE = re.compile(r"--[^\n]*")
_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_LITERAL_RE = re.compile(r"'(?:[^']|'')*'")


def _blank(match: re.Match) -> str:
    """Replace a span with spaces, preserving newlines so line numbers hold."""
    return re.sub(r"[^\n]", " ", match.group(0))


def _strip_comments(source: str) -> str:
    """Blank out comments and string literals while preserving line numbers.

    Prose inside comments and literals produces phantom objects ("FROM the
    table", "per second"), which inflate blast radius and teach people to
    distrust the graph. A graph nobody trusts is worse than no graph.
    """
    text = _BLOCK_COMMENT_RE.sub(_blank, source)
    text = _LINE_COMMENT_RE.sub(_blank, text)
    return _LITERAL_RE.sub(_blank, text)

# Reference patterns. Deliberately conservative: a missed edge is a smaller
# problem than a fabricated one, because a fabricated edge inflates blast radius
# and trains people to ignore the graph.
_REF_PATTERNS = (
    (re.compile(r"\bFROM\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "reads"),
    (re.compile(r"\bJOIN\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "reads"),
    (re.compile(r"\bINSERT\s+INTO\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "writes"),
    (re.compile(r"\bUPDATE\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "writes"),
    (re.compile(r"\bDELETE\s+FROM\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "writes"),
    (re.compile(r"\bMERGE\s+INTO\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "writes"),
    (re.compile(r"\bREFERENCES\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?", re.IGNORECASE), "fk"),
)
_INDEX_ON_RE = re.compile(r"\bON\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?\s*\(", re.IGNORECASE)
_TRIGGER_ON_RE = re.compile(
    r"\b(?:BEFORE|AFTER|INSTEAD\s+OF)\b[\s\S]{0,120}?\bON\s+(?:\"?([\w$#]+)\"?\.)?\"?([\w$#]+)\"?",
    re.IGNORECASE,
)
_CALL_RE = re.compile(r"\b([\w$#]+)\s*\.\s*([\w$#]+)\s*\(", re.IGNORECASE)

_KEYWORDS = {
    "SELECT", "DUAL", "TABLE", "VALUES", "WHERE", "SET", "AND", "OR", "NOT",
    "NULL", "DELETE", "UPDATE", "INSERT", "INTO", "FROM", "JOIN", "ON", "AS",
    "BY", "GROUP", "ORDER", "HAVING", "UNION", "ALL", "DISTINCT", "CASE",
    "WHEN", "THEN", "ELSE", "END", "LOOP", "IF", "BEGIN", "DECLARE", "EXCEPTION",
    "LATERAL", "ONLY", "USING", "MERGE", "RETURNING", "PIVOT", "UNPIVOT",
}
_BUILTIN_PACKAGES = {
    "DBMS_OUTPUT", "DBMS_SQL", "DBMS_ASSERT", "DBMS_LOB", "DBMS_UTILITY",
    "DBMS_SCHEDULER", "DBMS_STATS", "DBMS_MVIEW", "DBMS_SPM", "DBMS_XPLAN",
    "DBMS_SESSION", "DBMS_APPLICATION_INFO", "DBMS_RANDOM", "DBMS_CRYPTO",
    "UTL_FILE", "UTL_RAW", "UTL_HTTP", "SYS", "STANDARD", "UT", "ANYDATA",
}


@dataclass(frozen=True)
class ObjectRef:
    name: str
    kind: str = ""

    def __str__(self) -> str:
        return f"{self.name}" + (f" ({self.kind})" if self.kind else "")


@dataclass
class ObjectNode:
    name: str
    kind: str
    file: str
    line: int
    #: name -> relationship ("reads", "writes", "calls", "fk", "indexes", "triggers")
    depends_on: Dict[str, str] = field(default_factory=dict)


@dataclass
class DependencyGraph:
    nodes: Dict[str, ObjectNode] = field(default_factory=dict)
    #: Reverse edges: object -> objects that depend on it.
    dependents: Dict[str, Set[str]] = field(default_factory=dict)
    unresolved: Set[str] = field(default_factory=set)
    files_scanned: int = 0

    def add_edge(self, source: str, target: str, relationship: str) -> None:
        if source == target:
            return
        node = self.nodes.get(source)
        if node is not None:
            node.depends_on.setdefault(target, relationship)
        self.dependents.setdefault(target, set()).add(source)
        if target not in self.nodes:
            self.unresolved.add(target)

    def impact(self, name: str, max_depth: int = 6) -> List[Tuple[str, int, str]]:
        """Transitive dependents of ``name`` — the blast radius of changing it."""
        target = name.upper()
        seen: Set[str] = {target}
        frontier: List[Tuple[str, int, str]] = [(target, 0, "")]
        out: List[Tuple[str, int, str]] = []
        while frontier:
            current, depth, _ = frontier.pop(0)
            if depth >= max_depth:
                continue
            for dependent in sorted(self.dependents.get(current, ())):
                if dependent in seen:
                    continue
                seen.add(dependent)
                relationship = self.nodes[dependent].depends_on.get(current, "") if dependent in self.nodes else ""
                out.append((dependent, depth + 1, relationship))
                frontier.append((dependent, depth + 1, relationship))
        return out

    def stats(self) -> Dict[str, int]:
        kinds: Dict[str, int] = {}
        for node in self.nodes.values():
            kinds[node.kind] = kinds.get(node.kind, 0) + 1
        kinds["_edges"] = sum(len(n.depends_on) for n in self.nodes.values())
        kinds["_unresolved"] = len(self.unresolved)
        return kinds


# ---------------------------------------------------------------------------

def build_graph(
    root: str | Path,
    extensions: Sequence[str] = CODE_EXTENSIONS,
    exclude_dirs: Iterable[str] = DEFAULT_EXCLUDES,
) -> DependencyGraph:
    graph = DependencyGraph()
    raw_sources = list(iter_sources(root, extensions, exclude_dirs))
    graph.files_scanned = len(raw_sources)
    sources: List[Tuple[str, str]] = [(p, _strip_comments(s)) for p, s in raw_sources]

    # Pass 1: declare every object, so pass 2 can tell a real object from a noun.
    for relative, source in sources:
        for match in _CREATE_RE.finditer(source):
            kind = re.sub(r"\s+", " ", match.group(1).upper())
            name = match.group(3).upper()
            line = source[: match.start()].count("\n") + 1
            key = name
            if key not in graph.nodes or kind == "PACKAGE BODY":
                graph.nodes[key] = ObjectNode(name=name, kind=kind, file=relative, line=line)

    # Pass 2: edges.
    for relative, source in sources:
        _edges_for_source(graph, relative, source)

    graph.unresolved = {u for u in graph.unresolved if u not in graph.nodes}
    return graph


def _owning_object(graph: DependencyGraph, source: str, position: int) -> Optional[str]:
    """Which declared object encloses this character offset?"""
    owner = None
    for match in _CREATE_RE.finditer(source):
        if match.start() > position:
            break
        owner = match.group(3).upper()
    return owner


def _edges_for_source(graph: DependencyGraph, relative: str, source: str) -> None:
    for regex, relationship in _REF_PATTERNS:
        for match in regex.finditer(source):
            target = (match.group(2) or "").upper()
            if not _plausible(target):
                continue
            owner = _owning_object(graph, source, match.start())
            if owner:
                graph.add_edge(owner, target, relationship)

    for match in _INDEX_ON_RE.finditer(source):
        owner = _owning_object(graph, source, match.start())
        target = (match.group(2) or "").upper()
        if owner and _plausible(target) and graph.nodes.get(owner, ObjectNode("", "", "", 0)).kind == "INDEX":
            graph.add_edge(owner, target, "indexes")

    for match in _TRIGGER_ON_RE.finditer(source):
        owner = _owning_object(graph, source, match.start())
        target = (match.group(2) or "").upper()
        if owner and _plausible(target) and "TRIGGER" in graph.nodes.get(owner, ObjectNode("", "", "", 0)).kind:
            graph.add_edge(owner, target, "triggers")

    for match in _CALL_RE.finditer(source):
        package = match.group(1).upper()
        if package in _BUILTIN_PACKAGES or not _plausible(package):
            continue
        owner = _owning_object(graph, source, match.start())
        if owner and package in graph.nodes:
            graph.add_edge(owner, package, "calls")


def _plausible(name: str) -> bool:
    return bool(name) and name not in _KEYWORDS and not name.isdigit() and len(name) > 1


# ---------------------------------------------------------------------------

def summarize(graph: DependencyGraph, focus: Optional[str] = None) -> str:
    out: List[str] = ["# Repository Dependency Graph", ""]
    stats = graph.stats()
    kinds = ", ".join(f"{k}={v}" for k, v in sorted(stats.items()) if not k.startswith("_"))
    out.append(
        f"Scanned {graph.files_scanned} file(s): {len(graph.nodes)} object(s) "
        f"({kinds}), {stats['_edges']} edge(s)."
    )
    out.append("")

    if focus:
        target = focus.upper()
        out.append(f"## Blast radius of changing `{target}`")
        out.append("")
        if target not in graph.nodes and target not in graph.dependents:
            out.append(f"`{target}` is not declared or referenced anywhere in this repository.")
            return "\n".join(out)
        impact = graph.impact(target)
        if not impact:
            out.append("No repository object depends on it. That does not mean nothing does — "
                       "see the caveat below.")
        else:
            out.append("| Dependent | Depth | Relationship | Location |")
            out.append("|---|---:|---|---|")
            for name, depth, relationship in impact:
                node = graph.nodes.get(name)
                location = f"`{node.file}:{node.line}`" if node else "—"
                out.append(f"| {name} | {depth} | {relationship or 'transitive'} | {location} |")
        out.append("")
        direct = graph.nodes.get(target)
        if direct and direct.depends_on:
            out.append("### What it depends on")
            out.append("")
            for dep, relationship in sorted(direct.depends_on.items()):
                out.append(f"- {relationship}: `{dep}`")
            out.append("")
    else:
        out.append("## Objects")
        out.append("")
        out.append("| Object | Kind | Location | Depends on | Depended on by |")
        out.append("|---|---|---|---:|---:|")
        for name, node in sorted(graph.nodes.items()):
            out.append(
                f"| {name} | {node.kind} | `{node.file}:{node.line}` | "
                f"{len(node.depends_on)} | {len(graph.dependents.get(name, ()))} |"
            )
        out.append("")

    if graph.unresolved:
        out.append("## Referenced but not declared in this repository")
        out.append("")
        out.append(
            "These are read or written by repository code but never created by it — "
            "another schema, another codebase, or an object created outside version "
            "control:"
        )
        out.append("")
        out.append(", ".join(f"`{u}`" for u in sorted(graph.unresolved)[:40]))
        out.append("")

    out.append("## Caveat")
    out.append("")
    out.append(
        "This graph is built from repository source, not from the data dictionary. It "
        "cannot see objects that exist only in the database, dependencies created "
        "through dynamic SQL, or grants. Confirm blast radius against `DBA_DEPENDENCIES` "
        "before any HIGH-risk change."
    )
    return "\n".join(out)
