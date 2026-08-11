"""Sensitive-content redaction for diagnostics artefacts — Section 17.15.

An AWR report is production metadata: host names, DB/instance names, IPs,
schema and object names, and literal values embedded in SQL text (which are
frequently real customer data). Sending an unredacted production report to an
external model is a **Critical** finding for this solution, so redaction runs
inside the pipeline, before anything is serialised for a model, and every
substitution is logged.

Redaction is *stable*: the same input token always maps to the same token
(``HOST_1``, ``SCHEMA_2``), so correlation and comparison still work on the
redacted pack.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .model import AwrReport

# String literals inside SQL text are the highest-risk content: they can carry
# customer identifiers, emails, card fragments and names.
_STRING_LITERAL_RE = re.compile(r"'((?:[^']|'')*)'")
_NUMERIC_LITERAL_RE = re.compile(r"(?<![\w.:])(\d{4,})(?![\w.])")
# Anchored so an Oracle version string ("19.0.0.0.0") is not read as an IP.
_IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
_EMAIL_RE = re.compile(r"\b[\w.%-]+@[\w.-]+\.[A-Za-z]{2,}\b")
_HOSTNAME_RE = re.compile(r"\b(?=[a-zA-Z0-9-]*[a-zA-Z])[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+){2,}\b")

#: Bind placeholders and short numbers are safe and must survive so that SQL
#: normalisation still matches repository code.
_SAFE_LITERALS = {"Y", "N", "0", "1"}


@dataclass
class RedactionPolicy:
    """What to redact. Defaults are the safe-for-external-model setting."""

    host_names: bool = True
    db_names: bool = True
    schema_names: bool = True
    object_names: bool = False        # kept by default: needed for code correlation
    sql_literals: bool = True
    ip_addresses: bool = True
    emails: bool = True
    # Schemas that are Oracle-supplied and carry no customer information.
    keep_schemas: frozenset = frozenset(
        {"SYS", "SYSTEM", "SYSAUX", "DBSNMP", "OUTLN", "XDB", "AUDSYS", "PUBLIC", "ORDSYS"}
    )

    @classmethod
    def local_only(cls) -> "RedactionPolicy":
        """Nothing leaves the machine — used for on-prem/offline analysis."""
        return cls(
            host_names=False,
            db_names=False,
            schema_names=False,
            sql_literals=False,
            ip_addresses=False,
            emails=False,
        )


@dataclass
class Redactor:
    policy: RedactionPolicy = field(default_factory=RedactionPolicy)
    _map: Dict[str, str] = field(default_factory=dict)
    _counters: Dict[str, int] = field(default_factory=dict)
    log: List[Dict[str, str]] = field(default_factory=list)

    # -- token allocation ------------------------------------------------
    def _token(self, kind: str, value: str) -> str:
        key = f"{kind}:{value.upper()}"
        if key not in self._map:
            self._counters[kind] = self._counters.get(kind, 0) + 1
            token = f"{kind}_{self._counters[kind]}"
            self._map[key] = token
            self.log.append({"kind": kind, "original_length": str(len(value)), "token": token})
        return self._map[key]

    # -- primitives ------------------------------------------------------
    def value(self, kind: str, text: str) -> str:
        if not text:
            return text
        return self._token(kind, text)

    def sql_text(self, sql: str) -> str:
        """Replace literals in SQL text while keeping the statement shape."""
        if not sql:
            return sql
        redacted = sql
        if self.policy.emails:
            redacted = _EMAIL_RE.sub(lambda m: self._token("EMAIL", m.group(0)), redacted)
        if self.policy.ip_addresses:
            redacted = _IPV4_RE.sub(lambda m: self._token("IP", m.group(0)), redacted)
        if self.policy.sql_literals:
            redacted = _STRING_LITERAL_RE.sub(self._string_literal, redacted)
            redacted = _NUMERIC_LITERAL_RE.sub(
                lambda m: ":N" if len(m.group(1)) >= 4 else m.group(1), redacted
            )
        return redacted

    def _string_literal(self, match: re.Match) -> str:
        content = match.group(1)
        if content.upper() in _SAFE_LITERALS or len(content) <= 1:
            return match.group(0)
        self.log.append({"kind": "SQL_LITERAL", "original_length": str(len(content)), "token": ":L"})
        return ":L"

    def free_text(self, text: str) -> str:
        if not text:
            return text
        redacted = text
        if self.policy.emails:
            redacted = _EMAIL_RE.sub(lambda m: self._token("EMAIL", m.group(0)), redacted)
        if self.policy.ip_addresses:
            redacted = _IPV4_RE.sub(lambda m: self._token("IP", m.group(0)), redacted)
        if self.policy.host_names:
            redacted = _HOSTNAME_RE.sub(lambda m: self._token("HOST", m.group(0)), redacted)
        return redacted


def redact_report(report: AwrReport, policy: Optional[RedactionPolicy] = None) -> AwrReport:
    """Redact an :class:`AwrReport` in place and record what was removed.

    Returns the same object so it can be chained; the redaction log is written
    to ``report.redaction_log`` and rendered in the output contract, because a
    silent redaction is as untrustworthy as none at all.
    """
    redactor = Redactor(policy or RedactionPolicy())
    pol = redactor.policy

    if pol.host_names and report.instance.host:
        report.instance.host = redactor.value("HOST", report.instance.host)
    if pol.db_names:
        if report.instance.db_name:
            report.instance.db_name = redactor.value("DB", report.instance.db_name)
        if report.instance.instance_name:
            report.instance.instance_name = redactor.value("INST", report.instance.instance_name)
        if report.instance.db_id:
            report.instance.db_id = redactor.value("DBID", report.instance.db_id)

    for sql_id, text in list(report.sql_text.items()):
        report.sql_text[sql_id] = redactor.sql_text(text)
    for row in report.top_sql.values():
        row.sql_text = redactor.sql_text(row.sql_text)
        if pol.schema_names and row.module:
            row.module = redactor.free_text(row.module)

    if pol.schema_names:
        for segment in report.segments:
            if segment.owner and segment.owner.upper() not in pol.keep_schemas:
                segment.owner = redactor.value("SCHEMA", segment.owner)
            if pol.object_names and segment.segment:
                segment.segment = redactor.value("OBJECT", segment.segment)

    # Parameter values can embed paths, hosts and connect strings.
    for name, value in list(report.parameters.items()):
        report.parameters[name] = redactor.free_text(value)
    for name, value in list(report.changed_parameters.items()):
        report.changed_parameters[name] = redactor.free_text(value)

    report.redaction_log = redactor.log
    return report


def redaction_summary(report: AwrReport) -> str:
    if not report.redaction_log:
        return "No redaction applied (policy: local-only)."
    counts: Dict[str, int] = {}
    for entry in report.redaction_log:
        counts[entry["kind"]] = counts.get(entry["kind"], 0) + 1
    parts = ", ".join(f"{kind}={count}" for kind, count in sorted(counts.items()))
    return f"Redacted before leaving the environment: {parts}."


def contains_sensitive_markers(text: str) -> bool:
    """Pre-flight used by tests: does this text still carry raw sensitive data?"""
    return bool(_EMAIL_RE.search(text) or _IPV4_RE.search(text))
