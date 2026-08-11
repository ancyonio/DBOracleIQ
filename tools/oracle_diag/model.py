"""Data model for parsed diagnostics and the findings derived from them.

Every numeric field carries the AWR section it came from so the final report
can cite evidence (Section 33: an AWR number that cannot be traced to a report
section must not appear in the output).
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Evidence primitives
# ---------------------------------------------------------------------------

EVIDENCE_CLASSES = ("OBSERVED", "INFERRED", "RECOMMENDED", "VALIDATED", "UNKNOWN")
CONFIDENCE_LEVELS = ("HIGH", "MEDIUM", "LOW")
RISK_LEVELS = ("LOW", "MEDIUM", "HIGH")


@dataclass
class Metric:
    """A single parsed number with its provenance."""

    name: str
    value: Optional[float]
    unit: str = ""
    section: str = ""          # AWR section the value was parsed from
    raw: str = ""              # verbatim cell text, for auditability

    @property
    def present(self) -> bool:
        return self.value is not None


@dataclass
class WaitEventRow:
    event: str
    waits: Optional[float] = None
    total_wait_seconds: Optional[float] = None
    avg_wait_ms: Optional[float] = None
    pct_db_time: Optional[float] = None
    wait_class: str = ""
    section: str = "Top 10 Foreground Events by Total Wait Time"


@dataclass
class TopSqlRow:
    sql_id: str
    elapsed_seconds: Optional[float] = None
    executions: Optional[float] = None
    elapsed_per_exec: Optional[float] = None
    pct_db_time: Optional[float] = None
    cpu_seconds: Optional[float] = None
    buffer_gets: Optional[float] = None
    physical_reads: Optional[float] = None
    rows_processed: Optional[float] = None
    parse_calls: Optional[float] = None
    plan_hash_value: Optional[str] = None
    module: str = ""
    sql_text: str = ""
    sections: List[str] = field(default_factory=list)

    # Populated by the correlation stage (Section 17.7).
    repo_file: Optional[str] = None
    repo_line: Optional[int] = None
    repo_object: Optional[str] = None
    match_method: Optional[str] = None
    match_score: Optional[float] = None
    is_recursive_sql: bool = False

    @property
    def gets_per_exec(self) -> Optional[float]:
        if self.buffer_gets is None or not self.executions:
            return None
        return self.buffer_gets / self.executions

    @property
    def rows_per_exec(self) -> Optional[float]:
        if self.rows_processed is None or not self.executions:
            return None
        return self.rows_processed / self.executions


@dataclass
class SegmentRow:
    owner: str = ""
    segment: str = ""
    segment_type: str = ""
    tablespace: str = ""
    value: Optional[float] = None
    pct: Optional[float] = None
    statistic: str = ""     # e.g. "Row Lock Waits", "Buffer Busy Waits"


@dataclass
class AdvisoryRow:
    """One row of a memory advisory curve (Section 17.8)."""

    size_factor: Optional[float] = None
    size_value: Optional[float] = None
    estimate: Optional[float] = None      # est. time / est. reads / est. hits
    estimate_label: str = ""


@dataclass
class SnapshotInfo:
    begin_snap: Optional[int] = None
    end_snap: Optional[int] = None
    begin_time: str = ""
    end_time: str = ""
    elapsed_minutes: Optional[float] = None
    db_time_minutes: Optional[float] = None
    begin_sessions: Optional[float] = None
    end_sessions: Optional[float] = None
    startup_time_begin: str = ""
    startup_time_end: str = ""
    #: True when the report itself declares a shutdown/startup inside the
    #: window, or when the begin/end startup times differ. Either way the
    #: cumulative statistics reset and every delta in the report is invalid.
    restart_detected: bool = False
    restart_evidence: str = ""


@dataclass
class InstanceInfo:
    db_name: str = ""
    db_id: str = ""
    instance_name: str = ""
    instance_number: Optional[int] = None
    release: str = ""
    rac: bool = False
    is_global_report: bool = False       # awrgrpt (all instances)
    host: str = ""
    cpus: Optional[float] = None
    cores: Optional[float] = None
    sockets: Optional[float] = None
    memory_gb: Optional[float] = None
    edition: str = ""


@dataclass
class AwrReport:
    """Everything deterministically extracted from one AWR report."""

    source_path: str = ""
    source_format: str = ""              # "html" | "text"
    report_kind: str = "awr"             # awr | awr-global | awr-sql | awr-diff | ash | addm | statspack
    instance: InstanceInfo = field(default_factory=InstanceInfo)
    snapshot: SnapshotInfo = field(default_factory=SnapshotInfo)

    load_profile: Dict[str, Metric] = field(default_factory=dict)
    time_model: Dict[str, Metric] = field(default_factory=dict)
    efficiency_ratios: Dict[str, Metric] = field(default_factory=dict)   # quarantined, see ratios.py
    instance_activity: Dict[str, Metric] = field(default_factory=dict)
    host_cpu: Dict[str, Metric] = field(default_factory=dict)

    foreground_events: List[WaitEventRow] = field(default_factory=list)
    background_events: List[WaitEventRow] = field(default_factory=list)
    wait_classes: List[WaitEventRow] = field(default_factory=list)

    top_sql: Dict[str, TopSqlRow] = field(default_factory=dict)          # keyed by SQL_ID
    sql_text: Dict[str, str] = field(default_factory=dict)               # SQL_ID -> full text

    # RAC (Section 17.10). Populated from a global report (awrgrpt) or from the
    # RAC sections of a single-instance report.
    global_cache: Dict[str, Metric] = field(default_factory=dict)
    rac_instances: List[Dict[str, str]] = field(default_factory=list)

    segments: List[SegmentRow] = field(default_factory=list)
    advisories: Dict[str, List[AdvisoryRow]] = field(default_factory=dict)
    parameters: Dict[str, str] = field(default_factory=dict)
    changed_parameters: Dict[str, str] = field(default_factory=dict)

    sections_found: List[str] = field(default_factory=list)
    sections_missing: List[str] = field(default_factory=list)
    parse_warnings: List[str] = field(default_factory=list)
    redaction_log: List[Dict[str, str]] = field(default_factory=list)

    # ---- derived ----------------------------------------------------
    @property
    def average_active_sessions(self) -> Optional[float]:
        """AAS = DB Time / Elapsed Time — both parsed from the snapshot header."""
        if not self.snapshot.db_time_minutes or not self.snapshot.elapsed_minutes:
            return None
        return self.snapshot.db_time_minutes / self.snapshot.elapsed_minutes

    @property
    def db_time_seconds(self) -> Optional[float]:
        if self.snapshot.db_time_minutes is None:
            return None
        return self.snapshot.db_time_minutes * 60.0

    def has_section(self, name: str) -> bool:
        return any(name.lower() in s.lower() for s in self.sections_found)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    """An evidence-backed finding. Mirrors the Section 6.16 output contract."""

    title: str
    awr_section: str
    metric: str                       # "log file sync = 41.2% of DB Time"
    pct_db_time: Optional[float] = None
    affected: str = ""                # SQL_ID / object / wait class
    root_cause: str = ""
    code_correlation: str = ""        # file:line, or "" when unmatched
    recommendation: str = ""
    expected_impact: str = "UNKNOWN"
    risk: str = "MEDIUM"
    confidence: str = "LOW"
    evidence_class: str = "OBSERVED"
    validation: str = ""
    requires_human_approval: bool = False
    category: str = "performance"     # performance | schema | parameter | security

    def sort_key(self) -> float:
        return -(self.pct_db_time or 0.0)


@dataclass
class ValidityVerdict:
    status: str = "VALID"             # VALID | QUESTIONABLE | INVALID
    reasons: List[str] = field(default_factory=list)

    @property
    def analyzable(self) -> bool:
        return self.status != "INVALID"

    def add(self, status: str, reason: str) -> None:
        order = {"VALID": 0, "QUESTIONABLE": 1, "INVALID": 2}
        if order[status] > order[self.status]:
            self.status = status
        if reason not in self.reasons:
            self.reasons.append(reason)
