"""Evidence-backed findings engine.

Turns parsed metrics into findings that satisfy the Section 6.16 contract:
every finding names the AWR section it came from, the measured value, its
share of DB Time, a root-cause hypothesis, a code correlation where one
exists, an expected impact, a risk level, a confidence level and the
validation that would confirm it.

Rules only fire on **time-based** evidence. Ratios never produce a finding
(Section 17.6); they appear as corroborating notes only.
"""

from __future__ import annotations

from typing import List, Optional

from . import ratios, waits
from .correlate import CorrelationResult, match_confidence
from .dbtime import (
    MATERIALITY_PCT,
    WorkloadProfile,
    classify_sql_problem,
    is_material,
    rank_foreground_events,
)
from .model import AwrReport, Finding
from .numbers import pct_of, to_float

# A statement below this share of DB Time is listed but not raised as a finding.
SQL_MATERIALITY_PCT = 5.0
SEGMENT_MATERIALITY_PCT = 10.0


def build_findings(
    report: AwrReport,
    profile: WorkloadProfile,
    correlation: Optional[CorrelationResult] = None,
) -> List[Finding]:
    findings: List[Finding] = []
    findings.extend(_wait_event_findings(report, profile))
    findings.extend(_sql_findings(report, correlation))
    findings.extend(_commit_pattern_finding(report, correlation))
    findings.extend(_parse_findings(report, profile))
    findings.extend(_segment_findings(report))
    findings.extend(_advisory_findings(report, profile))
    findings.extend(_parameter_change_findings(report))
    findings.extend(_rac_findings(report))

    findings.sort(key=lambda f: f.sort_key())
    # Enforced, not merely intended: this raises if a rule ever regresses into
    # ratio-based tuning.
    ratios.assert_no_ratio_recommendation(findings)
    return findings


# ---------------------------------------------------------------------------

def _wait_event_findings(report: AwrReport, profile: WorkloadProfile) -> List[Finding]:
    findings: List[Finding] = []
    for event in rank_foreground_events(report):
        if not is_material(event.pct_db_time):
            continue
        knowledge = waits.lookup(event.event)
        # Oracle lists DB CPU inside the foreground-events table, but it is
        # service time, not a wait — labelling it a "wait event" is precisely
        # the misreading Section 17.5 warns about.
        is_cpu = event.event.strip().lower() in ("db cpu", "cpu time")
        label = (
            f"CPU service time consumes {event.pct_db_time:.1f}% of DB Time"
            if is_cpu
            else f"Wait event '{event.event}' consumes {event.pct_db_time:.1f}% of DB Time"
        )
        metric = f"{event.event} = {event.total_wait_seconds or float('nan'):,.0f} s"
        if event.pct_db_time is not None:
            metric += f" ({event.pct_db_time:.1f}% of DB Time)"
        if event.avg_wait_ms is not None:
            metric += f", avg {event.avg_wait_ms:.2f} ms"

        findings.append(
            Finding(
                title=label,
                awr_section=event.section,
                metric=metric,
                pct_db_time=event.pct_db_time,
                affected=f"wait class {event.wait_class}" if event.wait_class else event.event,
                root_cause=waits.interpret(event.event, event.wait_class),
                recommendation=(
                    f"Look in the code for: {knowledge.code_cause} "
                    "Confirm with the evidence named under Validation before changing anything."
                    if knowledge and knowledge.code_cause
                    else "Identify the SQL and sessions contributing this wait before changing anything."
                ),
                expected_impact=_impact_from_pct(event.pct_db_time),
                risk="LOW",  # investigation, not a change
                confidence="HIGH" if event.pct_db_time and event.pct_db_time >= 20 else "MEDIUM",
                evidence_class="OBSERVED",
                validation=waits.next_evidence(event.event),
                category="performance",
            )
        )
    if profile.classification == "CPU-BOUND" and profile.db_cpu_pct is not None:
        findings.append(
            Finding(
                title="Workload is CPU-bound",
                awr_section="Time Model Statistics",
                metric=f"DB CPU = {profile.db_cpu_pct:.1f}% of DB Time",
                pct_db_time=profile.db_cpu_pct,
                affected="instance",
                root_cause=(
                    "DB Time is dominated by CPU service time, not by waits. The instance is "
                    "executing too much work per request (logical reads, executions, PL/SQL calls)."
                ),
                recommendation=(
                    "Reduce work: target the statements at the top of 'SQL ordered by Gets' and "
                    "'SQL ordered by CPU Time'; cut buffer gets per execution and execution counts. "
                    "Do not pursue I/O tuning or memory resizing for this profile."
                ),
                expected_impact=_impact_from_pct(profile.db_cpu_pct),
                risk="LOW",
                confidence="HIGH",
                evidence_class="OBSERVED",
                validation="Re-measure DB CPU % of DB Time and buffer gets per execution in the next window.",
            )
        )
    return findings


def _sql_findings(report: AwrReport, correlation: Optional[CorrelationResult]) -> List[Finding]:
    from .dbtime import rank_top_sql

    findings: List[Finding] = []
    for row in rank_top_sql(report, limit=10):
        if not is_material(row.pct_db_time, SQL_MATERIALITY_PCT):
            continue
        location = ""
        confidence = "LOW"
        if row.repo_file:
            location = f"{row.repo_file}:{row.repo_line}"
            if row.repo_object:
                location += f" ({row.repo_object})"
            location += f" [match: {row.match_method}]"
            confidence = match_confidence(row.match_method)

        shape = classify_sql_problem(row)
        metric_parts = []
        if row.elapsed_seconds is not None:
            metric_parts.append(f"elapsed {row.elapsed_seconds:,.0f} s")
        if row.executions is not None:
            metric_parts.append(f"{row.executions:,.0f} executions")
        if row.elapsed_per_exec is not None:
            metric_parts.append(f"{row.elapsed_per_exec:.3f} s/exec")
        if row.gets_per_exec is not None:
            metric_parts.append(f"{row.gets_per_exec:,.0f} gets/exec")

        findings.append(
            Finding(
                title=f"SQL_ID {row.sql_id} accounts for {row.pct_db_time:.1f}% of DB Time",
                awr_section=", ".join(sorted(set(row.sections))) or "SQL ordered by Elapsed Time",
                metric="; ".join(metric_parts) or "metrics not present in the supplied report",
                pct_db_time=row.pct_db_time,
                affected=row.sql_id,
                root_cause=shape,
                code_correlation=location or "Not found in the repository — see Unmatched SQL.",
                recommendation=_sql_recommendation(row, shape),
                expected_impact=_impact_from_pct(row.pct_db_time),
                risk="MEDIUM",
                confidence=confidence if row.repo_file else "LOW",
                evidence_class="OBSERVED",
                validation=(
                    "Capture the runtime plan (DBMS_XPLAN.DISPLAY_CURSOR 'ALLSTATS LAST' or "
                    f"DBMS_SQLTUNE.REPORT_SQL_MONITOR for SQL_ID {row.sql_id}), then compare "
                    "elapsed/exec, gets/exec and PLAN_HASH_VALUE against this baseline."
                ),
            )
        )
    return findings


def _sql_recommendation(row, shape: str) -> str:
    if shape.startswith("EXECUTION-COUNT"):
        return (
            "Do not tune the statement in isolation — reduce how often it is called. Look for a "
            "row-by-row caller in PL/SQL or the application and replace it with a set-based "
            "statement, a bulk fetch, or a cached lookup."
        )
    if shape.startswith("PER-EXECUTION"):
        return (
            "Treat as a plan/access-path problem: obtain the runtime plan, compare E-Rows vs "
            "A-Rows to find the cardinality break, and fix statistics or the access path before "
            "considering an index or a hint."
        )
    return (
        "Obtain the runtime plan and per-execution metrics before choosing between reducing call "
        "frequency and fixing the access path."
    )


def _commit_pattern_finding(report: AwrReport, correlation: Optional[CorrelationResult]) -> List[Finding]:
    """`log file sync` + high commit count = commit-in-loop, the classic PL/SQL defect."""
    sync = next(
        (e for e in report.foreground_events if e.event.strip().lower() == "log file sync"),
        None,
    )
    if not sync or not is_material(sync.pct_db_time):
        return []

    commits = report.instance_activity.get("user commits")
    executes = report.load_profile.get("executes (sql):") or report.load_profile.get("executes (sql)")
    detail = []
    if commits and commits.value is not None:
        detail.append(f"user commits = {commits.value:,.0f} (Instance Activity Statistics)")
    if sync.pct_db_time is not None:
        detail.append(f"log file sync = {sync.pct_db_time:.1f}% of DB Time")
    if sync.avg_wait_ms is not None:
        detail.append(f"avg wait {sync.avg_wait_ms:.2f} ms")

    correlated = ""
    if correlation:
        for row in correlation.matched:
            if row.repo_file and row.sql_id in report.top_sql:
                correlated = f"{row.repo_file}:{row.repo_line} ({row.repo_object or 'unknown unit'})"
                break

    low_latency = sync.avg_wait_ms is not None and sync.avg_wait_ms < 5.0
    root = (
        "Commit frequency, not redo write latency: the average log file sync is "
        f"{sync.avg_wait_ms:.2f} ms, so each commit is cheap but there are very many of them — "
        "the signature of a COMMIT inside a row-by-row loop."
        if low_latency
        else "Either commit frequency or LGWR write latency; compare against 'log file parallel "
             "write' before concluding."
    )

    return [
        Finding(
            title="Commit latency dominates DB Time (log file sync)",
            awr_section="Top 10 Foreground Events by Total Wait Time; Instance Activity Statistics",
            metric="; ".join(detail),
            pct_db_time=sync.pct_db_time,
            affected="log file sync",
            root_cause=root,
            code_correlation=correlated or "Search the repository for COMMIT inside a cursor loop.",
            recommendation=(
                "Replace the row-by-row DML + COMMIT loop with BULK COLLECT ... LIMIT + FORALL "
                "(SAVE EXCEPTIONS) and a single commit per batch. Size LIMIT to bound PGA. "
                "Confirm the transaction boundary change is acceptable to the business process "
                "before applying it — restart/recovery semantics change."
            ),
            expected_impact=_impact_from_pct(sync.pct_db_time),
            risk="MEDIUM",
            confidence="HIGH" if low_latency and commits and commits.value else "MEDIUM",
            evidence_class="OBSERVED",
            validation=(
                "Re-run the same workload window and compare DB Time, log file sync % of DB Time, "
                "user commits, and elapsed time per execution against this baseline AWR."
            ),
        )
    ]


def _parse_findings(report: AwrReport, profile: WorkloadProfile) -> List[Finding]:
    """Literal SQL / parsing pressure — evidence is time and parse calls, not Soft Parse %."""
    if profile.hard_parse_pct is None or profile.hard_parse_pct < 5:
        return []
    parse_sql = [
        row for row in report.top_sql.values()
        if row.parse_calls and row.executions and row.parse_calls >= 0.9 * row.executions
    ]
    detail = f"hard parse elapsed time = {profile.hard_parse_pct:.1f}% of DB Time (Time Model Statistics)"
    if parse_sql:
        detail += f"; {len(parse_sql)} statement(s) parse on nearly every execution (SQL ordered by Parse Calls)"

    notes = ratios.corroborating_notes(report)
    return [
        Finding(
            title="Parsing consumes a material share of DB Time",
            awr_section="Time Model Statistics; SQL ordered by Parse Calls",
            metric=detail,
            pct_db_time=profile.hard_parse_pct,
            affected="shared pool / library cache",
            root_cause=(
                "Statements are being hard parsed repeatedly — typically literal SQL built by "
                "string concatenation instead of bind variables, or cursors closed and reopened "
                "per execution."
                + (" Corroborating: " + " ".join(notes) if notes else "")
            ),
            recommendation=(
                "Convert concatenated literals to bind variables (and validate any identifier "
                "that must stay dynamic with DBMS_ASSERT). Hold cursors open across executions "
                "where the design allows it. CURSOR_SHARING=FORCE is a containment measure, not "
                "a fix, and changes plans — treat it as a HIGH-risk parameter change."
            ),
            expected_impact=_impact_from_pct(profile.hard_parse_pct),
            risk="MEDIUM",
            confidence="MEDIUM",
            evidence_class="OBSERVED",
            validation=(
                "Compare hard parse elapsed time, parse calls per execution and library cache "
                "wait time in the next AWR window."
            ),
            category="performance",
        )
    ]


_SEGMENT_RULES = {
    "Row Lock Waits": (
        "Application row-lock hot spot: concurrent sessions update the same rows.",
        "Review the transaction design for this object — shorten the transaction, order updates "
        "consistently, or remove the shared counter/queue row. This is an application-design "
        "change, not a database setting.",
    ),
    "Buffer Busy Waits": (
        "Hot-block contention on this segment.",
        "Check for right-hand index growth (sequence/date leading column), a hot summary row, or "
        "insufficient freelists/ASSM sizing. Consider hash-partitioning the index or reversing "
        "the key only after confirming range scans are not required.",
    ),
    "ITL Waits": (
        "Interested Transaction List exhaustion on this segment.",
        "Raise INITRANS (and review PCTFREE) for the object so concurrent transactions can "
        "obtain an ITL slot. Requires a rebuild/move — schedule as a DDL change.",
    ),
    "Table Scans": (
        "This segment is being scanned repeatedly.",
        "Confirm from the plan whether the scan is intended (large row percentage) or the result "
        "of a missing/unusable index or a non-sargable predicate.",
    ),
}


def _segment_findings(report: AwrReport) -> List[Finding]:
    findings: List[Finding] = []
    for segment in report.segments:
        rule = _SEGMENT_RULES.get(segment.statistic)
        if not rule or segment.pct is None or segment.pct < SEGMENT_MATERIALITY_PCT:
            continue
        root_cause, recommendation = rule
        findings.append(
            Finding(
                title=f"Segment {segment.owner}.{segment.segment} tops '{segment.statistic}'",
                awr_section=f"Segments by {segment.statistic}",
                metric=f"{segment.statistic} = {segment.value:,.0f} ({segment.pct:.1f}% of total)"
                if segment.value is not None
                else f"{segment.statistic}: {segment.pct:.1f}% of total",
                pct_db_time=None,
                affected=f"{segment.owner}.{segment.segment} ({segment.segment_type})",
                root_cause=root_cause,
                recommendation=recommendation,
                expected_impact="MEDIUM",
                risk="MEDIUM",
                confidence="MEDIUM",
                evidence_class="OBSERVED",
                validation=(
                    "Correlate this segment with the SQL touching it (ASH by SQL_ID and object) "
                    "and re-check the segment statistic after the change."
                ),
                category="schema",
            )
        )
    return findings


def _advisory_findings(report: AwrReport, profile: WorkloadProfile) -> List[Finding]:
    """Read the advisory *curve*; a flat curve means more memory will not help."""
    findings: List[Finding] = []
    for name, rows in report.advisories.items():
        curve = [r for r in rows if r.size_factor is not None and r.estimate is not None]
        if len(curve) < 3:
            continue
        current = min(curve, key=lambda r: abs((r.size_factor or 0) - 1.0))
        largest = max(curve, key=lambda r: r.size_factor or 0)
        if not current.estimate:
            continue
        improvement = pct_of((current.estimate - (largest.estimate or 0)), current.estimate) or 0.0

        if improvement < 10:
            findings.append(
                Finding(
                    title=f"{name} advisory curve is flat — more memory will not help",
                    awr_section=f"Advisory Statistics ({name})",
                    metric=(
                        f"at size factor {largest.size_factor:.1f}x, {largest.estimate_label or 'estimate'} "
                        f"improves only {improvement:.1f}% vs current"
                    ),
                    affected=name,
                    root_cause=(
                        "The advisory projects almost no benefit from additional memory, so the "
                        "demand is caused by the SQL workload rather than by undersized memory."
                    ),
                    recommendation=(
                        "Do not resize. Fix the SQL that generates the demand (logical reads for "
                        "the buffer cache, workarea size/cardinality for PGA)."
                    ),
                    expected_impact="LOW",
                    risk="LOW",
                    confidence="MEDIUM",
                    evidence_class="OBSERVED",
                    validation="Re-read the advisory after the SQL work; the curve should not be the driver.",
                    category="parameter",
                )
            )
        else:
            findings.append(
                Finding(
                    title=f"{name} advisory projects a material gain from more memory",
                    awr_section=f"Advisory Statistics ({name})",
                    metric=(
                        f"at size factor {largest.size_factor:.1f}x, {largest.estimate_label or 'estimate'} "
                        f"improves {improvement:.1f}% vs current"
                    ),
                    affected=name,
                    root_cause=(
                        "The advisory curve still falls at larger sizes, so the component is "
                        "genuinely constrained for this workload."
                    ),
                    recommendation=(
                        f"Consider increasing {name} — but first confirm the SQL causing the demand "
                        "cannot be fixed. Memory parameter changes are HIGH risk and require DBA "
                        "review and a change window; never apply automatically. Never propose "
                        "undocumented (underscore) parameters."
                    ),
                    expected_impact="MEDIUM",
                    risk="HIGH",
                    confidence="MEDIUM",
                    evidence_class="INFERRED",
                    validation="Compare the advisory curve and DB Time in the next window after the change.",
                    requires_human_approval=True,
                    category="parameter",
                )
            )
    return findings


#: Cache-fusion block transfer above this is an interconnect problem, not a
#: SQL problem. Oracle's own guidance treats single-digit ms as unhealthy.
GC_LATENCY_MS_THRESHOLD = 4.0
#: Share of DB Time above which one RAC instance is carrying the cluster.
INSTANCE_SKEW_PCT = 70.0


def _gc(report: AwrReport, *names: str) -> Optional[float]:
    for name in names:
        metric = report.global_cache.get(name.lower())
        if metric and metric.value is not None:
            return metric.value
    return None


def _rac_findings(report: AwrReport) -> List[Finding]:
    """RAC-specific findings — Section 17.10."""
    if not report.global_cache and not report.rac_instances:
        return []

    findings: List[Finding] = []

    # --- Interconnect latency ---------------------------------------------
    cr_ms = _gc(report, "avg global cache cr block receive time (ms)",
                "avg global cache cr block receive time (us)")
    current_ms = _gc(report, "avg global cache current block receive time (ms)",
                     "avg global cache current block receive time (us)")
    worst = max([v for v in (cr_ms, current_ms) if v is not None], default=None)
    if worst is not None and worst >= GC_LATENCY_MS_THRESHOLD:
        findings.append(
            Finding(
                title=f"Cache-fusion block transfer is slow ({worst:.2f} ms)",
                awr_section="Global Cache and Enqueue Services - Workload Characteristics",
                metric=(
                    f"avg CR block receive {cr_ms if cr_ms is not None else 'n/a'} ms; "
                    f"avg current block receive {current_ms if current_ms is not None else 'n/a'} ms"
                ),
                affected="interconnect",
                root_cause=(
                    "Blocks are taking too long to move between instances. This is an "
                    "interconnect or LMS-servicing problem, not a SQL problem — tuning "
                    "statements will not shorten a transfer."
                ),
                recommendation=(
                    "Check interconnect hardware, MTU/jumbo frames and whether the private "
                    "network is genuinely private. Verify LMS processes are not CPU-starved. "
                    "Confirm the cluster interconnect in use via the Cluster Interconnect "
                    "section rather than assuming."
                ),
                expected_impact="HIGH",
                risk="HIGH",
                confidence="MEDIUM",
                evidence_class="OBSERVED",
                validation="Re-measure block receive times after the network change; compare gc wait totals.",
                requires_human_approval=True,
                category="parameter",
            )
        )

    # --- Where are blocks served from? -------------------------------------
    local_pct = _gc(report, "buffer access - local cache %")
    remote_pct = _gc(report, "buffer access - remote cache %")
    if remote_pct is not None and remote_pct >= 15:
        findings.append(
            Finding(
                title=f"{remote_pct:.1f}% of buffer accesses are served from a remote instance",
                awr_section="Global Cache Efficiency Percentages",
                metric=(
                    f"local cache {local_pct if local_pct is not None else 'n/a'}%, "
                    f"remote cache {remote_pct:.1f}%"
                ),
                affected="cluster-wide block sharing",
                root_cause=(
                    "The same blocks are hot on more than one instance, so every access "
                    "pays a network round trip. This is a workload-partitioning problem: "
                    "the application is not service-affinitised."
                ),
                recommendation=(
                    "Partition the workload by service so a given object is worked by one "
                    "instance where possible. Review sequence caching and right-growing "
                    "indexes, which are the classic cluster-wide hot spots. Confirm against "
                    "'gc buffer busy' and Segments by Global Cache Buffer Busy before acting."
                ),
                expected_impact="MEDIUM",
                risk="MEDIUM",
                confidence="MEDIUM",
                evidence_class="OBSERVED",
                validation="Compare remote cache % and gc wait time after re-partitioning services.",
            )
        )

    # --- Instance skew ------------------------------------------------------
    skew = _instance_skew(report)
    if skew:
        instance, share = skew
        findings.append(
            Finding(
                title=f"Workload is skewed onto instance {instance} ({share:.0f}% of DB Time)",
                awr_section="RAC Instance List",
                metric=f"instance {instance} carries {share:.0f}% of cluster DB Time",
                affected=f"instance {instance}",
                root_cause=(
                    "One node is doing most of the work. The cluster is providing "
                    "availability but not scalability, and that node's limits are the "
                    "cluster's limits."
                ),
                recommendation=(
                    "Review service-to-instance mapping and connection-pool configuration. "
                    "This is a configuration change, not a code change — do not tune SQL to "
                    "compensate for an unbalanced cluster."
                ),
                expected_impact="MEDIUM",
                risk="MEDIUM",
                confidence="MEDIUM",
                evidence_class="OBSERVED",
                validation="Compare per-instance DB Time in the next global (awrgrpt) report.",
            )
        )
    return findings


def _instance_skew(report: AwrReport) -> Optional[tuple]:
    """Largest instance share of DB Time, if a global report supplied one."""
    shares: List[tuple] = []
    for entry in report.rac_instances:
        name = ""
        value = None
        for key, raw in entry.items():
            low = key.lower()
            if "instance" in low and not name:
                name = raw
            if "db time" in low or "%" in low:
                parsed = to_float(raw)
                if parsed is not None:
                    value = parsed
        if name and value is not None:
            shares.append((name, value))
    if not shares:
        return None
    total = sum(v for _, v in shares)
    if total <= 0:
        return None
    name, value = max(shares, key=lambda kv: kv[1])
    share = value / total * 100.0
    return (name, share) if share >= INSTANCE_SKEW_PCT and len(shares) > 1 else None


def _parameter_change_findings(report: AwrReport) -> List[Finding]:
    if not report.changed_parameters:
        return []
    listed = "; ".join(f"{k} {v}" for k, v in list(report.changed_parameters.items())[:10])
    return [
        Finding(
            title="Initialization parameters changed during the reporting window",
            awr_section="init.ora Parameters",
            metric=listed,
            affected="instance parameters",
            root_cause=(
                "A parameter changed between the begin and end snapshots. Parameter changes alter "
                "optimizer and memory behaviour and are a common cause of an apparent regression."
            ),
            recommendation=(
                "Correlate the change time with the onset of the problem before attributing it. "
                "Any parameter change is a HIGH-risk action requiring DBA approval and a rollback plan."
            ),
            expected_impact="UNKNOWN",
            risk="HIGH",
            confidence="MEDIUM",
            evidence_class="OBSERVED",
            validation="Compare an AWR window before and after the parameter change (see the compare command).",
            requires_human_approval=True,
            category="parameter",
        )
    ]


def _impact_from_pct(pct: Optional[float]) -> str:
    if pct is None:
        return "UNKNOWN"
    if pct >= 25:
        return "HIGH"
    if pct >= MATERIALITY_PCT:
        return "MEDIUM"
    return "LOW"


def not_determinable(report: AwrReport, correlation: Optional[CorrelationResult]) -> List[str]:
    """Section 17.16 mandates this list; its absence signals hallucination risk."""
    items: List[str] = []
    for section in report.sections_missing:
        items.append(f"{section}: not present in the supplied AWR report.")
    if not report.sql_text:
        items.append(
            "SQL text was not available, so no statement could be traced to repository code."
        )
    if report.instance.cores is None and report.instance.cpus is None:
        items.append("CPU core count not present — AAS could not be compared against capacity.")
    items.append(
        "Plan-level detail (row source statistics, E-Rows vs A-Rows) is not in an AWR report; "
        "capture DBMS_XPLAN.DISPLAY_CURSOR or SQL Monitor for any statement to be tuned."
    )
    items.append(
        "Sub-window spikes and blocking chains are averaged away by AWR; use ASH "
        "(DBA_HIST_ACTIVE_SESS_HISTORY) for the same period to resolve them."
    )
    if correlation and correlation.unmatched:
        items.append(
            f"{len(correlation.unmatched)} top statement(s) could not be located in this "
            "repository — see the Unmatched SQL section."
        )
    return items
