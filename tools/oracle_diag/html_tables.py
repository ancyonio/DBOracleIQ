"""Stdlib HTML table extractor for AWR/ASH/ADDM HTML reports.

Deliberately dependency-free (``html.parser``) so the toolchain runs on any
machine with CPython 3.9+ and never requires an outbound package install on a
locked-down DBA workstation.

AWR HTML is machine-generated and very regular:

    <a class="awr" name="top-events-fg"></a>
    <h3 class="awr">Top 10 Foreground Events by Total Wait Time</h3>
    <table border="0" class="tdiff" summary="This table displays top 10 ...">
      <tr><th>Event</th><th>Waits</th>...</tr>
      <tr><td>log file sync</td><td>486,190</td>...</tr>
    </table>

Anchor names differ between Oracle versions, so a table is identified by the
*combination* of the nearest preceding anchor name, the nearest preceding
heading text and its own ``summary`` attribute. Section matching upstream is
keyword-based against that combined label, which survives version drift.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import List, Optional

from .numbers import clean_text

_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "b"}


@dataclass
class HtmlTable:
    """One parsed HTML table plus the context that identifies it."""

    headers: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    summary: str = ""
    anchor: str = ""
    heading: str = ""
    index: int = -1
    #: True when the table had no <th> row and the first data row was promoted
    #: to headers. Consumers that expect a label/value layout (Instance
    #: Efficiency in older reports) must put that row back before parsing.
    synthesized_header: bool = False
    #: True when the document ended before this table was closed.
    truncated: bool = False

    @property
    def label(self) -> str:
        """Combined identity text used for keyword-based section matching."""
        return " | ".join(p for p in (self.anchor, self.heading, self.summary) if p)

    def column_index(self, *keywords: str) -> Optional[int]:
        """Index of the first header containing all ``keywords`` (case-insensitive).

        Header text varies across versions ("Elapsed Time (s)" vs
        "Elapsed Time (sec)"), so callers match on stable fragments.
        """
        wanted = [k.lower() for k in keywords]
        for i, header in enumerate(self.headers):
            low = header.lower()
            if all(w in low for w in wanted):
                return i
        return None

    def cell(self, row: List[str], *keywords: str) -> str:
        idx = self.column_index(*keywords)
        if idx is None or idx >= len(row):
            return ""
        return row[idx]

    def as_dicts(self) -> List[dict]:
        return [
            {self.headers[i]: value for i, value in enumerate(row) if i < len(self.headers)}
            for row in self.rows
        ]


class _AwrHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: List[HtmlTable] = []
        self._table_stack: List[HtmlTable] = []
        self._row: Optional[List[str]] = None
        self._row_is_header = False
        self._cell: Optional[List[str]] = None
        self._heading_buf: Optional[List[str]] = None
        self._last_anchor = ""
        self._last_heading = ""

    # -- structure -----------------------------------------------------
    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and "name" in attributes:
            self._last_anchor = attributes.get("name", "")
        elif tag in _HEADING_TAGS:
            self._heading_buf = []
        elif tag == "table":
            self._table_stack.append(
                HtmlTable(
                    summary=clean_text(attributes.get("summary", "")),
                    anchor=self._last_anchor,
                    heading=self._last_heading,
                    index=len(self.tables) + len(self._table_stack),
                )
            )
        elif tag == "tr" and self._table_stack:
            self._row = []
            self._row_is_header = False
        elif tag in ("td", "th") and self._table_stack:
            self._cell = []
            if tag == "th":
                self._row_is_header = True

    def handle_endtag(self, tag):
        if tag in _HEADING_TAGS and self._heading_buf is not None:
            text = clean_text(" ".join(self._heading_buf))
            if text:
                self._last_heading = text
            self._heading_buf = None
        elif tag in ("td", "th") and self._cell is not None:
            if self._row is not None:
                self._row.append(clean_text(" ".join(self._cell)))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            table = self._table_stack[-1] if self._table_stack else None
            if table is not None and self._row:
                if self._row_is_header and not table.headers:
                    table.headers = self._row
                else:
                    table.rows.append(self._row)
            self._row = None
        elif tag == "table" and self._table_stack:
            table = self._table_stack.pop()
            # A header-less table (some AWR sub-tables) still carries data;
            # promote the first row so callers can address columns by name, and
            # record that we did so — the row is data, not a header.
            if not table.headers and table.rows:
                table.headers = table.rows.pop(0)
                table.synthesized_header = True
            self.tables.append(table)

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)
        elif self._heading_buf is not None:
            self._heading_buf.append(data)


def extract_tables(html: str) -> List[HtmlTable]:
    """Parse every table in an AWR/ASH HTML report.

    Malformed or truncated HTML is tolerated: whatever closed cleanly is
    returned, and an unterminated trailing table is recovered so a truncated
    report still yields its earlier sections (the validity gate is what
    decides whether that is enough to analyse).
    """
    parser = _AwrHtmlParser()
    parser.feed(html)
    parser.close()
    # Recover tables left open by truncation, outermost last.
    while parser._table_stack:  # noqa: SLF001 - same module, deliberate
        table = parser._table_stack.pop()
        if not table.headers and table.rows:
            table.headers = table.rows.pop(0)
            table.synthesized_header = True
        if table.rows or table.headers:
            table.truncated = True
            parser.tables.append(table)
    return parser.tables


def find_tables(tables: List[HtmlTable], *keyword_sets: str) -> List[HtmlTable]:
    """Return tables whose label contains every keyword in any keyword set.

    Each argument is a space-separated keyword set, e.g.
    ``find_tables(tables, "sql elapsed", "sql ordered by elapsed")``.
    """
    matches: List[HtmlTable] = []
    for table in tables:
        label = table.label.lower()
        for keyword_set in keyword_sets:
            if all(word in label for word in keyword_set.lower().split()):
                matches.append(table)
                break
    return matches
