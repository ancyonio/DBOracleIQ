"""Tolerant numeric parsing for AWR cell values.

AWR renders the same quantity in many shapes depending on version, report
format and locale-ish formatting applied by the report generator:

    "1,234.56"   "12.3%"   "1,234M"   "3,048.7 (mins)"   "N/A"   "&nbsp;"

Every extractor in this package goes through here so that a value either
becomes a float or becomes ``None`` — it never becomes a guess.
"""

from __future__ import annotations

import re
from typing import Optional

_UNIT_MULTIPLIERS = {
    "K": 1e3,
    "M": 1e6,
    "G": 1e9,
    "T": 1e12,
}

# Matches an optionally signed number with , thousands separators and an
# optional single-letter magnitude suffix.
_NUM_RE = re.compile(
    r"""(?P<sign>[-+]?)
        (?P<int>\d{1,3}(?:,\d{3})+|\d+)
        (?P<frac>\.\d+)?
        \s*
        (?P<unit>[KMGT])?
    """,
    re.VERBOSE,
)

_NULLISH = {"", "n/a", "na", "-", "--", "null", "none", "nbsp", "&nbsp;"}


def clean_text(value: object) -> str:
    """Normalise an HTML/text cell to plain, single-spaced text."""
    if value is None:
        return ""
    text = str(value)
    text = text.replace("\xa0", " ").replace("&nbsp;", " ")
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def to_float(value: object) -> Optional[float]:
    """Parse a numeric AWR cell. Returns ``None`` when there is no number.

    ``None`` is a first-class outcome: a caller that gets ``None`` must report
    the metric as absent rather than substituting a default.
    """
    text = clean_text(value)
    if not text or text.lower() in _NULLISH:
        return None

    match = _NUM_RE.search(text)
    if not match:
        return None

    raw = match.group("sign") + match.group("int").replace(",", "")
    if match.group("frac"):
        raw += match.group("frac")
    try:
        number = float(raw)
    except ValueError:  # pragma: no cover - guarded by the regex
        return None

    unit = match.group("unit")
    if unit:
        # Only treat the suffix as a magnitude when it is not glued to a word
        # (e.g. "12M" is 12 million, "12 Mb" is not handled here).
        tail = text[match.end():].lstrip()
        if not tail[:1].isalpha():
            number *= _UNIT_MULTIPLIERS[unit]
    return number


def to_int(value: object) -> Optional[int]:
    number = to_float(value)
    return None if number is None else int(round(number))


def percent(value: object) -> Optional[float]:
    """Parse a percentage cell as a plain number (``"41.2%"`` -> ``41.2``)."""
    return to_float(value)


def minutes_from_time_cell(value: object) -> Optional[float]:
    """Parse an AWR elapsed/DB-Time cell into minutes.

    Handles the shapes AWR uses for the snapshot header, e.g.::

        "60.02 (mins)"      -> 60.02
        "214.71 (mins)"     -> 214.71
        "1.5 (hrs)"         -> 90.0
        "3,601.2 (secs)"    -> 60.02
    """
    text = clean_text(value).lower()
    number = to_float(text)
    if number is None:
        return None
    if "hr" in text or "hour" in text:
        return number * 60.0
    if "sec" in text:
        return number / 60.0
    return number


def safe_div(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def pct_of(part: Optional[float], whole: Optional[float]) -> Optional[float]:
    ratio = safe_div(part, whole)
    return None if ratio is None else ratio * 100.0
