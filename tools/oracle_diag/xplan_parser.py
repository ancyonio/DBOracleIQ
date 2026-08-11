"""Execution-plan parser — `DBMS_XPLAN.DISPLAY_CURSOR(... 'ALLSTATS LAST')`.

Until now, plan reasoning in this solution was model-side: the runtime plan was
pasted into a prompt and the model was trusted to read `E-Rows` against
`A-Rows` correctly. That is the same failure mode the AWR toolchain exists to
prevent, one level down.

This module makes it deterministic. It parses the row-source table into typed
plan lines and computes the two things that actually decide a tuning verdict:

* **Cardinality misestimate** — where `E-Rows` diverges from `A-Rows`. The
  optimizer's mistake is nearly always upstream of the plan shape, so the
  largest misestimate closest to the leaves is the root cause, not the
  expensive-looking operation at the top.
* **Work concentration** — which line actually consumed the buffer gets.
  `Buffers` is cumulative up the tree, so a parent's own cost is its total
  minus its children's.

`EXPLAIN PLAN` output (estimates only, no `A-Rows`) is detected and rejected:
it cannot support a cardinality finding, and pretending otherwise is how
confident wrong advice gets produced.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .numbers import clean_text, to_float

#: A misestimate at or above this factor is material.
MISESTIMATE_FACTOR = 10.0

_SQL_ID_RE = re.compile(r"SQL_ID\s+([0-9a-z]{13})", re.IGNORECASE)
_PLAN_HASH_RE = re.compile(r"Plan hash value:\s*(\d+)", re.IGNORECASE)
_SEPARATOR_RE = re.compile(r"^\s*[-=]{10,}\s*$")
_ATIME_RE = re.compile(r"^(\d+):(\d{2}):(\d{2})(?:\.(\d+))?$")


@dataclass
class PlanLine:
    id: int
    depth: int
    operation: str
    name: str = ""
    starts: Optional[float] = None
    e_rows: Optional[float] = None
    a_rows: Optional[float] = None
    a_time_seconds: Optional[float] = None
    buffers: Optional[float] = None
    reads: Optional[float] = None
    used_mem: str = ""
    has_predicate: bool = False
    raw: str = ""

    # Derived
    self_buffers: Optional[float] = None
    misestimate_factor: Optional[float] = None
    misestimate_direction: str = ""     # "under" | "over" | ""

    @property
    def label(self) -> str:
        return f"{self.operation}{' ' + self.name if self.name else ''}"


@dataclass
class ExecutionPlan:
    sql_id: str = ""
    child_number: Optional[int] = None
    plan_hash_value: str = ""
    lines: List[PlanLine] = field(default_factory=list)
    predicates: Dict[str, str] = field(default_factory=dict)
    source_path: str = ""
    has_actuals: bool = False
    notes: List[str] = field(default_factory=list)

    @property
    def total_buffers(self) -> Optional[float]:
        root = next((l for l in self.lines if l.id == 0), None)
        return root.buffers if root else None

    @property
    def rows_returned(self) -> Optional[float]:
        root = next((l for l in self.lines if l.id == 0), None)
        return root.a_rows if root else None

    @property
    def elapsed_seconds(self) -> Optional[float]:
        root = next((l for l in self.lines if l.id == 0), None)
        return root.a_time_seconds if root else None


class NotAnExecutionPlan(ValueError):
    """The supplied text is not a recognisable DBMS_XPLAN row-source table."""


class EstimatesOnlyPlan(ValueError):
    """EXPLAIN PLAN output: estimates with no actuals, so no cardinality verdict."""


# ---------------------------------------------------------------------------

def parse_plan(path: str | Path) -> ExecutionPlan:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    plan = parse_plan_string(text)
    plan.source_path = str(path)
    return plan


def parse_plan_string(text: str) -> ExecutionPlan:
    plan = ExecutionPlan()

    match = _SQL_ID_RE.search(text)
    if match:
        plan.sql_id = match.group(1)
    child = re.search(r"child number\s+(\d+)", text, re.IGNORECASE)
    if child:
        plan.child_number = int(child.group(1))
    hash_match = _PLAN_HASH_RE.search(text)
    if hash_match:
        plan.plan_hash_value = hash_match.group(1)

    header, rows = _extract_table(text)
    if header is None:
        raise NotAnExecutionPlan(
            "No DBMS_XPLAN row-source table found (expected a pipe-delimited "
            "block with an 'Id' and 'Operation' column)."
        )

    columns = _column_map(header)
    if "a-rows" not in columns:
        raise EstimatesOnlyPlan(
            "Plan contains no A-Rows column — this is EXPLAIN PLAN output, which "
            "shows only the optimizer's estimate. Capture the runtime plan with "
            "GATHER_PLAN_STATISTICS and DBMS_XPLAN.DISPLAY_CURSOR(..., 'ALLSTATS LAST')."
        )
    plan.has_actuals = True

    for raw in rows:
        line = _parse_line(raw, columns)
        if line is not None:
            plan.lines.append(line)

    plan.predicates = _parse_predicates(text)
    _derive(plan)
    return plan


def _extract_table(text: str):
    """Return (header_cells, data_rows) for the row-source table."""
    header: Optional[List[str]] = None
    rows: List[str] = []
    for raw in text.splitlines():
        if _SEPARATOR_RE.match(raw):
            continue
        if "|" not in raw:
            # Blank line after rows have started ends the table.
            if rows and not raw.strip():
                break
            continue
        cells = [clean_text(c) for c in raw.strip().strip("|").split("|")]
        joined = " ".join(cells).lower()
        if header is None:
            if "id" in [c.strip().lower() for c in cells] and "operation" in joined:
                header = cells
            continue
        if not any(cells):
            continue
        rows.append(raw)
    return header, rows


def _column_map(header: List[str]) -> Dict[str, int]:
    return {clean_text(c).lower().strip(): i for i, c in enumerate(header) if clean_text(c)}


def _parse_line(raw: str, columns: Dict[str, int]) -> Optional[PlanLine]:
    cells = [c for c in raw.strip().strip("|").split("|")]
    if len(cells) < 2:
        return None

    id_cell = cells[columns.get("id", 0)] if columns.get("id", 0) < len(cells) else ""
    has_predicate = "*" in id_cell
    id_text = id_cell.replace("*", "").strip()
    if not id_text.isdigit():
        return None

    operation_idx = columns.get("operation", 1)
    operation_raw = cells[operation_idx] if operation_idx < len(cells) else ""
    # Indentation in the Operation column encodes tree depth; two spaces per level.
    stripped = operation_raw.lstrip()
    depth = max(0, (len(operation_raw) - len(stripped) - 1) // 1)

    def cell(*names: str) -> str:
        for name in names:
            idx = columns.get(name)
            if idx is not None and idx < len(cells):
                return clean_text(cells[idx])
        return ""

    return PlanLine(
        id=int(id_text),
        depth=depth,
        operation=clean_text(stripped),
        name=cell("name"),
        starts=to_float(cell("starts")),
        e_rows=to_float(cell("e-rows", "rows")),
        a_rows=to_float(cell("a-rows")),
        a_time_seconds=_a_time(cell("a-time")),
        buffers=to_float(cell("buffers")),
        reads=to_float(cell("reads")),
        used_mem=cell("used-mem"),
        has_predicate=has_predicate,
        raw=raw.rstrip(),
    )


def _a_time(value: str) -> Optional[float]:
    """`00:00:01.23` -> 1.23 seconds."""
    match = _ATIME_RE.match(clean_text(value))
    if not match:
        return None
    hours, minutes, seconds, frac = match.groups()
    total = int(hours) * 3600 + int(minutes) * 60 + int(seconds)
    if frac:
        total += float("0." + frac)
    return total


def _parse_predicates(text: str) -> Dict[str, str]:
    """Predicate Information block: `   1 - access("A"."ID"="B"."ID")`."""
    predicates: Dict[str, str] = {}
    in_block = False
    for raw in text.splitlines():
        if re.search(r"Predicate Information", raw, re.IGNORECASE):
            in_block = True
            continue
        if in_block:
            if re.search(r"^\s*(Note|Column Projection|Outline Data)", raw, re.IGNORECASE):
                break
            match = re.match(r"\s*(\d+)\s*-\s*(.+)$", raw)
            if match:
                predicates[match.group(1)] = match.group(2).strip()
            elif raw.strip() and predicates:
                # continuation line
                last = list(predicates)[-1]
                predicates[last] += " " + raw.strip()
    return predicates


def _derive(plan: ExecutionPlan) -> None:
    """Self-cost and cardinality misestimate per line."""
    by_id = {line.id: line for line in plan.lines}
    # Buffers is cumulative; a parent's own work is its total minus its children's.
    children: Dict[int, List[PlanLine]] = {}
    stack: List[PlanLine] = []
    for line in plan.lines:
        while stack and stack[-1].depth >= line.depth:
            stack.pop()
        if stack:
            children.setdefault(stack[-1].id, []).append(line)
        stack.append(line)

    for line in plan.lines:
        kids = children.get(line.id, [])
        if line.buffers is not None:
            child_buffers = sum(k.buffers or 0 for k in kids)
            line.self_buffers = max(0.0, line.buffers - child_buffers)

        # Per-start estimate: the optimizer estimates rows per execution of the
        # row source, so comparing against total A-Rows over N starts is wrong.
        if line.e_rows is not None and line.a_rows is not None:
            starts = line.starts or 1
            expected = line.e_rows * starts
            actual = line.a_rows
            if expected > 0 and actual > 0:
                if actual > expected:
                    line.misestimate_factor = actual / expected
                    line.misestimate_direction = "under"
                else:
                    line.misestimate_factor = expected / actual
                    line.misestimate_direction = "over"
            elif expected == 0 and actual > 0:
                line.misestimate_factor = float("inf")
                line.misestimate_direction = "under"

    if not by_id:
        plan.notes.append("No plan lines parsed.")


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def worst_misestimates(plan: ExecutionPlan, threshold: float = MISESTIMATE_FACTOR) -> List[PlanLine]:
    """Material misestimates, deepest first — the leaf mistake causes the rest."""
    bad = [
        l for l in plan.lines
        if l.misestimate_factor is not None and l.misestimate_factor >= threshold
    ]
    bad.sort(key=lambda l: (-l.depth, -(l.misestimate_factor or 0)))
    return bad


def heaviest_lines(plan: ExecutionPlan, limit: int = 5) -> List[PlanLine]:
    """Lines by their own buffer gets, not their cumulative subtree total."""
    ranked = [l for l in plan.lines if l.self_buffers]
    ranked.sort(key=lambda l: -(l.self_buffers or 0))
    return ranked[:limit]


def summarize(plan: ExecutionPlan) -> str:
    out: List[str] = ["# Execution Plan Analysis", ""]
    out.append(f"- SQL_ID: `{plan.sql_id or 'not present'}`")
    out.append(f"- Plan hash value: {plan.plan_hash_value or 'not present'}")
    if plan.elapsed_seconds is not None:
        out.append(f"- Elapsed (A-Time at line 0): {plan.elapsed_seconds:.3f} s")
    if plan.total_buffers is not None:
        out.append(f"- Total buffer gets: {plan.total_buffers:,.0f}")
    if plan.rows_returned is not None:
        out.append(f"- Rows returned: {plan.rows_returned:,.0f}")
    if plan.total_buffers and plan.rows_returned:
        out.append(
            f"- Buffers per row returned: {plan.total_buffers / max(plan.rows_returned, 1):,.1f}"
            "  *(the single best efficiency indicator for a statement)*"
        )
    out.append("")

    misestimates = worst_misestimates(plan)
    out.append("## Cardinality")
    out.append("")
    if misestimates:
        out.append(
            f"{len(misestimates)} line(s) misestimated by {MISESTIMATE_FACTOR:.0f}x or more. "
            "The deepest one is listed first: fix that, and the estimates above it "
            "usually correct themselves."
        )
        out.append("")
        out.append("| Id | Operation | Starts | E-Rows | A-Rows | Factor | Direction |")
        out.append("|---:|---|---:|---:|---:|---:|---|")
        for l in misestimates:
            factor = "inf" if l.misestimate_factor == float("inf") else f"{l.misestimate_factor:,.0f}x"
            out.append(
                f"| {l.id} | {l.label} | {l.starts or 1:,.0f} | {l.e_rows:,.0f} | "
                f"{l.a_rows:,.0f} | {factor} | {l.misestimate_direction}-estimated |"
            )
        out.append("")
        out.append(
            "> An under-estimate drives the optimizer toward nested loops and index "
            "access it cannot afford; an over-estimate drives it toward hash joins and "
            "full scans it does not need. Correct the statistics, histogram or "
            "predicate that caused it before considering a hint."
        )
    else:
        out.append(
            f"No line misestimated by {MISESTIMATE_FACTOR:.0f}x or more — the optimizer's "
            "cardinality model is working for this statement. If it is still slow, the "
            "problem is the amount of work being asked for, not the plan choice."
        )
    out.append("")

    heavy = heaviest_lines(plan)
    if heavy:
        out.append("## Work concentration (self buffer gets, children excluded)")
        out.append("")
        out.append("| Id | Operation | Self buffers | A-Rows | A-Time (s) |")
        out.append("|---:|---|---:|---:|---:|")
        for l in heavy:
            out.append(
                f"| {l.id} | {l.label} | {l.self_buffers:,.0f} | "
                f"{'' if l.a_rows is None else format(l.a_rows, ',.0f')} | "
                f"{'' if l.a_time_seconds is None else format(l.a_time_seconds, '.3f')} |"
            )
        out.append("")

    if plan.predicates:
        out.append("## Predicates")
        out.append("")
        for line_id, predicate in sorted(plan.predicates.items(), key=lambda kv: int(kv[0])):
            out.append(f"- **{line_id}** — `{predicate}`")
        out.append("")

    out.append("## Not determinable from this plan")
    out.append("")
    out.append("- Whether this execution is representative: one capture is one execution.")
    out.append("- Concurrency effects (blocking, contention) — use ASH for the same period.")
    out.append("- Whether a different plan exists for other bind values — check "
               "`DBA_HIST_SQLSTAT` for multiple `PLAN_HASH_VALUE`s.")
    return "\n".join(out)
