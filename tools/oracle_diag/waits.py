"""Oracle wait-event knowledge base — Section 17.5.

Two jobs:

1. Give every wait event a *correct* interpretation (a high
   ``db file sequential read`` is not "indexes are working", and a high
   ``db file scattered read`` is not "add an index").
2. Point from a wait event to the **code-level** cause worth looking for, so a
   finding can be traced into the repository instead of stopping at the event
   name.

Idle events are classified explicitly: they are never bottlenecks and must
never appear in a ranked findings list.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional
import re


@dataclass(frozen=True)
class WaitKnowledge:
    pattern: str                 # regex matched against the event name
    interpretation: str
    idle: bool = False
    code_cause: str = ""         # what to look for in the repository
    next_evidence: str = ""      # what would confirm or refute the hypothesis
    wait_class: str = ""


KNOWLEDGE: List[WaitKnowledge] = [
    # --- idle: never a bottleneck ---------------------------------------
    WaitKnowledge(
        r"^SQL\*Net message from client$",
        "Idle — the server is waiting for the application to send work. Not a database problem.",
        idle=True,
        wait_class="Idle",
    ),
    WaitKnowledge(r"^rdbms ipc message$", "Idle background wait.", idle=True, wait_class="Idle"),
    WaitKnowledge(r"^pmon timer$|^smon timer$", "Idle background timer.", idle=True, wait_class="Idle"),
    WaitKnowledge(r"^Streams AQ", "Idle queue wait.", idle=True, wait_class="Idle"),
    WaitKnowledge(r"^jobq slave wait$", "Idle job-queue slave wait.", idle=True, wait_class="Idle"),
    WaitKnowledge(r"^virtual circuit", "Idle shared-server wait.", idle=True, wait_class="Idle"),
    WaitKnowledge(r"^wait for unread message on broadcast channel$", "Idle.", idle=True, wait_class="Idle"),

    # --- user I/O ---------------------------------------------------------
    WaitKnowledge(
        r"^db file sequential read$",
        "Single-block read — typically index or rowid access. A high value means many "
        "single-block reads, NOT that indexing is healthy; it often indicates an index "
        "range scan with poor clustering or an over-indexed access path.",
        code_cause="Nested-loop driven row-at-a-time access; a query returning many rows "
                   "through an unselective index; PL/SQL loop issuing per-row SELECTs.",
        next_evidence="DBMS_XPLAN.DISPLAY_CURSOR('ALLSTATS LAST') on the top SQL: compare "
                      "Buffers per row returned and E-Rows vs A-Rows on the index step.",
        wait_class="User I/O",
    ),
    WaitKnowledge(
        r"^db file scattered read$",
        "Multi-block read — full table scan or index fast full scan. This is not "
        "automatically wrong: for a large row percentage a full scan is the correct plan.",
        code_cause="Missing or non-sargable predicate, or an intentional batch scan.",
        next_evidence="Plan + selectivity of the driving predicate; segment size vs rows returned.",
        wait_class="User I/O",
    ),
    WaitKnowledge(
        r"^direct path read$(?! temp)",
        "Serial direct-path read bypassing the buffer cache (large scans, parallel query).",
        code_cause="Large full scans, adaptive serial direct reads on big segments.",
        next_evidence="Segments by Direct Physical Reads; plan of the scanning SQL.",
        wait_class="User I/O",
    ),
    WaitKnowledge(
        r"^direct path (read|write) temp$",
        "Sort or hash workarea spilling to temp — a PGA-sizing or plan-quality problem.",
        code_cause="Under-estimated cardinality causing a hash join/sort to spill; "
                   "unnecessary DISTINCT/ORDER BY/UNION in the SQL.",
        next_evidence="Row-source statistics (OMem/1Mem/Used-Mem) from DISPLAY_CURSOR; "
                      "PGA advisory curve.",
        wait_class="User I/O",
    ),
    WaitKnowledge(
        r"^read by other session$",
        "Another session is already reading the same block — concurrency on a hot block, "
        "usually a symptom of the same inefficient plan running many times.",
        code_cause="Many concurrent executions of the same scan.",
        next_evidence="Segments by Buffer Busy Waits + ASH by SQL_ID.",
        wait_class="User I/O",
    ),

    # --- commit / redo -----------------------------------------------------
    WaitKnowledge(
        r"^log file sync$",
        "Commit latency: foreground waiting for LGWR to flush redo. Frequently caused by "
        "committing too often rather than by slow storage.",
        code_cause="COMMIT inside a row-by-row loop in PL/SQL — candidate for FORALL plus a "
                   "single commit per batch.",
        next_evidence="'user commits' in Instance Activity Statistics vs rows processed; "
                      "'log file parallel write' average to separate LGWR I/O latency from "
                      "commit frequency.",
        wait_class="Commit",
    ),
    WaitKnowledge(
        r"^log file parallel write$",
        "LGWR write latency to the redo logs — a storage-side measure, not an application one.",
        next_evidence="Compare with log file sync average; check IO Stats by function.",
        wait_class="System I/O",
    ),
    WaitKnowledge(
        r"^log buffer space$",
        "Redo generation outrunning the log buffer.",
        code_cause="Bulk DML without NOLOGGING/direct path where appropriate.",
        wait_class="Configuration",
    ),

    # --- concurrency -------------------------------------------------------
    WaitKnowledge(
        r"^buffer busy waits$",
        "Block-level contention — multiple sessions want the same block. Segment-level "
        "design issue (hot block, freelist/ASSM, right-hand index growth).",
        code_cause="Sequence-driven surrogate keys creating a right-hand-heavy index; "
                   "hot summary row updated by every transaction.",
        next_evidence="Segments by Buffer Busy Waits to identify the object.",
        wait_class="Concurrency",
    ),
    WaitKnowledge(
        r"^latch: shared pool$|^library cache: mutex X$|^latch: library cache$",
        "Parsing contention — usually literal SQL (no bind variables) or a high version count.",
        code_cause="String-concatenated dynamic SQL building literals instead of binds.",
        next_evidence="SQL ordered by Parse Calls and by Version Count; "
                      "'parse time elapsed' / 'hard parse elapsed time' in Time Model.",
        wait_class="Concurrency",
    ),
    WaitKnowledge(
        r"^cursor: pin S wait on X$",
        "Hard-parse concurrency — sessions waiting to build the same cursor.",
        code_cause="Literal SQL or frequent invalidations (DDL, stats gather on a hot object).",
        next_evidence="Hard parse elapsed time in Time Model; SQL ordered by Version Count.",
        wait_class="Concurrency",
    ),
    WaitKnowledge(
        r"^enq: TX - row lock contention$",
        "Application row-locking design: sessions serialise on the same rows.",
        code_cause="Long transactions, a queue/counter table, or update ordering that "
                   "creates lock convoys.",
        next_evidence="ASH BLOCKING_SESSION chain; Segments by Row Lock Waits.",
        wait_class="Application",
    ),
    WaitKnowledge(
        r"^enq: TX - index contention$",
        "Index block splits under concurrent inserts — right-hand index growth.",
        code_cause="Monotonically increasing key (sequence/date) as the leading index column.",
        next_evidence="Segments by ITL/Buffer Busy Waits on the index; index key design.",
        wait_class="Concurrency",
    ),
    WaitKnowledge(
        r"^enq: TM - contention$",
        "Table-level lock conflict — classically an unindexed foreign key during "
        "parent DML/DELETE, or concurrent DDL.",
        code_cause="Missing index on a foreign-key column.",
        next_evidence="Unindexed FK query against DBA_CONSTRAINTS/DBA_IND_COLUMNS.",
        wait_class="Application",
    ),
    WaitKnowledge(
        r"^enq: HW - contention$",
        "High-water-mark contention on concurrent inserts into the same segment.",
        next_evidence="Segment growth rate; consider partitioning or larger extents.",
        wait_class="Configuration",
    ),

    # --- RAC ---------------------------------------------------------------
    WaitKnowledge(
        r"^gc (buffer busy|cr block busy|current block busy)",
        "RAC block contention across instances — the same blocks are hot on more than "
        "one node.",
        code_cause="Workload not service-partitioned; global hot segment.",
        next_evidence="Global Cache Load Profile + interconnect latency in awrgrpt.",
        wait_class="Cluster",
    ),
    WaitKnowledge(
        r"^gc (cr|current) (block|grant) 2-way|3-way",
        "Normal cache-fusion transfer; latency matters more than count.",
        next_evidence="Interconnect statistics in the global report.",
        wait_class="Cluster",
    ),

    # --- network -----------------------------------------------------------
    WaitKnowledge(
        r"^SQL\*Net more data to client$",
        "Volume/round-trip effect: large result sets or a small array fetch size.",
        code_cause="Row-by-row fetch, or selecting more columns/rows than the client needs.",
        next_evidence="Rows per execution in SQL ordered by Executions; client array size.",
        wait_class="Network",
    ),
    WaitKnowledge(
        r"^SQL\*Net message to client$",
        "Usually trivial; significant values point at network or client-side stalls.",
        wait_class="Network",
    ),

    # --- CPU ---------------------------------------------------------------
    WaitKnowledge(
        r"^DB CPU$|^CPU time$",
        "CPU service time, not a wait. When it dominates DB Time the workload is "
        "CPU-bound and the fix is doing less work (fewer logical reads, fewer "
        "executions), not faster I/O.",
        code_cause="Excessive logical reads, PL/SQL loops, function calls inside SQL.",
        next_evidence="SQL ordered by CPU Time and by Gets; Buffer Gets per execution.",
        wait_class="CPU",
    ),
]

_COMPILED = [(re.compile(k.pattern, re.IGNORECASE), k) for k in KNOWLEDGE]

# Events matched by none of the patterns above but known to be idle classes.
IDLE_WAIT_CLASSES = {"idle"}


def lookup(event: str) -> Optional[WaitKnowledge]:
    for regex, knowledge in _COMPILED:
        if regex.search(event.strip()):
            return knowledge
    return None


def is_idle(event: str, wait_class: str = "") -> bool:
    if wait_class and wait_class.strip().lower() in IDLE_WAIT_CLASSES:
        return True
    knowledge = lookup(event)
    return bool(knowledge and knowledge.idle)


def interpret(event: str, wait_class: str = "") -> str:
    knowledge = lookup(event)
    if knowledge:
        return knowledge.interpretation
    if wait_class:
        return (
            f"No curated interpretation for '{event}' (wait class {wait_class}). "
            "Treat as UNKNOWN and verify against Oracle documentation before acting."
        )
    return (
        f"No curated interpretation for '{event}'. Treat as UNKNOWN and verify against "
        "Oracle documentation before acting."
    )


def code_cause(event: str) -> str:
    knowledge = lookup(event)
    return knowledge.code_cause if knowledge else ""


def next_evidence(event: str) -> str:
    knowledge = lookup(event)
    return knowledge.next_evidence if knowledge else (
        "Capture ASH for the same period and the runtime plan of the top SQL."
    )
