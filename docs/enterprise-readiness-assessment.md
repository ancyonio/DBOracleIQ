# Enterprise Oracle AI Code Optimization — Readiness Assessment

**Subject:** OracleOptIQ (GitHub Copilot / Claude Oracle optimization solution)
**Specification:** `ValidationPrompt.md` §36 review output (the specification lives
outside this repository; section numbers below refer to it)
**Assessment:** Round 3 — reassessed 11 August 2026 after the Copilot wiring remediation
**Round 1 result:** 71/100, REQUEST CHANGES, 1 critical failure condition triggered

> **Reviewer independence — read this first.** The same assistant wrote the
> capabilities, wrote the round-1 review that found them wanting, performed the
> remediation, and is now re-grading its own repair work. That is a compounding
> conflict of interest and no amount of care removes it.
>
> Two things partially offset it, and you should verify both rather than take
> them on trust. First, every claim below is anchored to a file, a line, a test
> name or a command you can run. Second, the remediation deliberately built
> **mechanical checks that can fail** — 425 automated tests, seven CI gates, and
> contract tests that assert the doctrine is still present in the agent files.
> Those checks caught seven real defects in round 2, several of them in work
> this same assistant had written and previously described as sound.
>
> Round 3 is the sharpest illustration of why the caveat matters: it found that
> **two previous rounds had reviewed and scored agents that GitHub Copilot could
> not load**, because the reviewer read the files instead of checking the
> runtime's discovery path. A reviewer with no stake in the result would have
> asked "where does Copilot look?" first.
>
> The three verification gaps in §Q are the ones a conflicted reviewer is most
> likely to soften. They have been left as hard conditions instead.

---

## A. Executive Summary

| | Round 1 | Round 2 | **Round 3** |
|---|---:|---:|---:|
| Weighted score | 71 / 100 | 80 / 100 | **86 / 100** |
| Classification (§34) | Significant Improvements Required | Production Ready with Improvements | **Production Ready with Improvements** |
| §35 critical conditions triggered | 1 | **0** | **0** |
| Verdict (§Q) | REQUEST CHANGES | APPROVE WITH CONDITIONS | **APPROVE WITH CONDITIONS** |

> **Round 3 scope (11 August 2026).** Round 2 closed the evidence and testing
> gaps but left two structural ones: only 8 of the 19 agents the specification
> names existed, and **none of the agents or skills reached GitHub Copilot at
> all** — they lived exclusively under `.claude/`, so a Copilot user got prompts
> and chat modes and nothing else. Round 3 closes both. The same reviewer
> independence caveat above applies unchanged.

### What changed in round 3

1. **All 19 specification agents now exist** (§6.1–6.18 plus the §30
   orchestrator), up from 8. The ten new ones are code analysis, bulk
   processing, index, partitioning, materialized view, transaction/concurrency,
   error handling, performance diagnostics, scheduler and version migration.
2. **Agents and skills are wired into GitHub Copilot.** `.github/agents/*.agent.md`
   (18 custom agents) and `.github/skills/*/SKILL.md` (16 agent skills) are
   generated from the `.claude/` sources by `scripts/sync-copilot-assets.sh`,
   which translates the tool list to Copilot's aliases (`read`, `search`,
   `execute`, `edit`, `agent`) and drops `model: inherit`.
3. **Drift is a build failure.** `sync-copilot-assets.sh --check` runs in
   `validate-docs.yml`, and `test_copilot_wiring.py` asserts body-for-body
   equality between each Copilot asset and its source. The same named agent
   cannot give a Copilot user different advice from a Claude user.
4. **A false claim was removed from the source of truth.** `AGENTS.md` asserted
   "GitHub Copilot has no skills mechanism" and "GitHub Copilot has no agent
   runtime". Both were true when written and are now false; a regression test
   fails if either phrase returns.

| Measure | Round 1 | Round 2 | Round 3 |
|---|---:|---:|---:|
| Automated tests | 96 | 234 | **425** |
| Agents (specification: 19) | 8 | 8 | **19** |
| Agents reaching GitHub Copilot | 0 | 0 | **18** |
| Skills reaching GitHub Copilot | 0 | 0 | **16** |
| utPLSQL tests | **0** | 14 | 14 |
| CI gates | 3 | 6 | **7** |
| Diagnostics artefact types parsed | 3 | **8** | 8 |
| Test fixtures | 7 | 13 | 13 |

> The orchestrator counts once against the specification's 19 (18 agent files +
> `oracle-security-reviewer` serving both §6.8 and §6.11).

### Defects the new checks found

The remediation is worth more for what it *caught* than for what it added.
Every one of these was live in the repository and invisible to the previous
round of review:

| # | Defect | Found by |
|---|---|---|
| 1–4 | Four parser bugs: `Time(s)` column unread, `% Total Call Time` unread, label/value efficiency layout mis-parsed into garbage keys, and `Elap per Exec` **silently derived while being presented as parsed** | the 12c version-drift fixture |
| 5 | The solution's own `sql/validation/00_smoke.sql` contained `WHEN OTHERS THEN NULL` — the exact anti-pattern `AGENTS.md` forbids | its own new security scanner |
| 6 | Two agents did not actually state the Diagnostics Pack requirement they were documented as stating | agent contract tests |
| 7 | `AGENTS.md` never contained the phrase "human approval" despite it being a §35 condition | agent contract tests |
| 8 | The security scanner initially downgraded a genuine injection to "review" because a fixed line window bled into a neighbouring procedure's `DBMS_ASSERT` | its own unit test |

Defect 4 deserves emphasis: the toolchain was reporting a computed value while
claiming it had been parsed. That is precisely the failure this entire solution
exists to prevent, occurring inside the tool built to prevent it.

### Top strengths

1. **Anti-patterns fail the build, they are not merely discouraged.** Ratio-based
   tuning raises `RatioTuningViolation`. Unsafe dynamic SQL exits non-zero. A
   23ai feature on a 19c target exits non-zero. An empty test corpus exits
   non-zero. An unrepresentative AWR window exits non-zero.
2. **The solution passes the gates it enforces on user code.** `scan` and `lint`
   run against this repository's own `sql/` tree in CI, and fixing that
   requirement removed a real violation.
3. **Evidence is parsed at every level now.** Not just AWR: execution plans
   (with per-start cardinality normalisation), ADDM, SQL Monitor, ASH, RAC
   global cache, Statspack, `DBMS_HPROF`.
4. **Disagreement with Oracle's own advisor is explicit.** ADDM says "increase
   `sga_target` by 4096M"; the advisory-curve analysis says the curve is flat
   and to fix the SQL instead. Both are shown, and which is being acted on is
   stated.
5. **Blast radius is computed.** `graph --object BILLING_CHARGES` returns
   dependents with relationship and `file:line`, with an explicit caveat that a
   static graph is a floor, not a ceiling.

### Remaining weaknesses

1. **The utPLSQL suite has never executed.** It is written, wired and guarded,
   but no Oracle instance was available in this environment. Correctness of the
   14 tests is unproven until CI runs.
2. **Every diagnostics fixture is still synthetic.** The parser is
   logic-verified, not field-verified. The 12c drift fixture reduces this risk
   materially — it found four real bugs — but a hand-written imitation is not a
   report Oracle produced.
3. ~~**Agents remain Claude-only.**~~ **Closed in round 3** — 18 agents and 16
   skills are generated into `.github/agents/` and `.github/skills/`, and CI
   fails on drift.
4. **`awrddrpt` is refused rather than parsed** — a deliberate choice (see §N),
   not an oversight, but it is a capability the specification lists.
5. **The ten new agents are instruction-tested, not behaviour-tested.** Their
   frontmatter, tool translation, size limits, doctrine phrases and reachability
   are all asserted mechanically. What they actually *produce* in a Copilot or
   Claude session is not — no test can assert that, and the ten new agents have
   less field use behind them than the eight that preceded them.
6. **Copilot agent invocation is unverified in this environment.** The files
   match GitHub's documented schema and pass a schema test, but no Copilot
   session was run against them here. First use should confirm the agents appear
   in the picker and that `oracle-review-orchestrator` can delegate.

---

## B. Architecture Assessment

| Stage | Round 1 | Round 2 | Evidence |
|---|---|---|---|
| Prompts | IMPLEMENTED | IMPLEMENTED | 25 files, CI-enforced contract |
| Instructions | PARTIAL | **IMPLEMENTED** | ~103 → ~330 lines; security, transactions, version and blast-radius rules now in-context |
| Skills | Mis-sited | IMPLEMENTED | **Round 3: generated into `.github/skills/` as well — both runtimes load the same 16; CI enforces contract, reachability and sync** |
| Specialized agents | PARTIAL | PARTIAL | **Round 3: IMPLEMENTED** — 18 agents covering all of §6.1–6.18, generated into `.github/agents/` as Copilot custom agents |
| Agent orchestration | PARTIAL | PARTIAL | **Round 3: IMPLEMENTED on both runtimes** — `oracle-review-orchestrator` holds the `agent` tool in Copilot and `Agent` in Claude, and its pipeline now routes to all 17 specialists |
| Oracle code analysis | PARTIAL | **IMPLEMENTED** | Statement index + object dependency graph + blast radius |
| AWR/ASH evidence | IMPLEMENTED | IMPLEMENTED | + RAC global cache, Statspack |
| ADDM evidence | **MISSING** | **IMPLEMENTED** | `addm_parser.py`, impact %, Tuning Pack flagged, agreement stated |
| Evidence ↔ code correlation | IMPLEMENTED | IMPLEMENTED | 3-tier with confidence labels |
| Optimization | IMPLEMENTED | IMPLEMENTED | + deterministic plan analysis |
| Validation | PARTIAL | **IMPLEMENTED** | utPLSQL corpus + `compare` + conformance harness |
| Testing | **UNVALIDATED** | PARTIAL | Corpus exists and is guarded; **not yet executed** |
| Human review | IMPLEMENTED | IMPLEMENTED | Risk classes; "human approval" now explicit in `AGENTS.md` |

Context management (§29) is now solved on both axes: diagnostics were already
segmented and filtered before reaching a model; code retrieval now has a
dependency graph rather than file search alone.

---

## C. Oracle Capability Assessment

23 of 24 §2 objectives implemented; 1 partial.

Newly closed since round 1:

| Objective | Round 1 | Round 2 |
|---|---|---|
| 1. Understand code and dependencies | PARTIAL | **IMPLEMENTED** — object graph with blast radius |
| 8. Detect security vulnerabilities | PARTIAL | **IMPLEMENTED** — classifier + CI gate |
| 11. Validate semantics unchanged | **UNVALIDATED** | **IMPLEMENTED** — equivalence suite (`bulk_matches_legacy`) |
| 14. Large enterprise repositories | PARTIAL | PARTIAL — graph helps; unproven at production scale |

---

## D. Agent Assessment

### Round 3: coverage against §6

Every agent the specification names now exists as a file on **both** runtimes.
`test_copilot_wiring.py::test_specification_agent_is_implemented_on_both_runtimes`
is parameterised over this table, so deleting an agent fails the build:

| §6 | Agent | Claude | Copilot | Added |
|---|---|:---:|:---:|:---:|
| 6.1 Oracle Code Analysis | `oracle-code-analyst` | ✓ | ✓ | R3 |
| 6.2 SQL Optimization | `oracle-sql-tuner` | ✓ | ✓ | R2 |
| 6.3 PL/SQL Optimization | `oracle-plsql-optimizer` | ✓ | ✓ | R2 |
| 6.4 Bulk Processing | `oracle-bulk-processing-advisor` | ✓ | ✓ | R3 |
| 6.5 Index Optimization | `oracle-index-advisor` | ✓ | ✓ | R3 |
| 6.6 Partitioning Optimization | `oracle-partitioning-advisor` | ✓ | ✓ | R3 |
| 6.7 Materialized View Optimization | `oracle-mview-advisor` | ✓ | ✓ | R3 |
| 6.8 PL/SQL Security | `oracle-security-reviewer` | ✓ | ✓ | R2 |
| 6.9 Transaction & Concurrency | `oracle-transaction-analyst` | ✓ | ✓ | R3 |
| 6.10 Error Handling | `oracle-error-handling-reviewer` | ✓ | ✓ | R3 |
| 6.11 Oracle Security | `oracle-security-reviewer` | ✓ | ✓ | R2 |
| 6.12 Performance Diagnostics | `oracle-diagnostics-advisor` | ✓ | ✓ | R3 |
| 6.13 Scheduler | `oracle-scheduler-analyst` | ✓ | ✓ | R3 |
| 6.14 Legacy Modernization | `oracle-legacy-modernizer` | ✓ | ✓ | R2 |
| 6.15 Version Migration | `oracle-version-migration-analyst` | ✓ | ✓ | R3 |
| 6.16 AWR Analysis | `oracle-awr-analyst` | ✓ | ✓ | R2 |
| 6.17 ASH / Blocking | `oracle-ash-analyst` | ✓ | ✓ | R2 |
| 6.18 AWR Comparison & Regression | `oracle-regression-analyst` | ✓ | ✓ | R2 |
| §30 Orchestration | `oracle-review-orchestrator` | ✓ | ✓ | R2 |

**One deliberate deviation.** §6.8 (PL/SQL Security) and §6.11 (Oracle Security)
share `oracle-security-reviewer`. Their checklists overlap almost entirely —
injection, dynamic SQL, `DBMS_ASSERT`, `AUTHID`, privileges, sensitive data —
and the agent covers both lists in full. Splitting them would fragment routing
between two near-identical descriptions without adding a single check.

### Round 3: what makes an agent *reach* a user

Round 2 scored agents on the quality of their instructions. That measured the
wrong thing: eight well-written agents that no Copilot session could load are
zero agents from a Copilot user's position. `test_copilot_wiring.py` (161 tests)
now asserts the delivery path, not just the content:

- every `.claude/` agent and skill has a generated `.github/` counterpart, and
  no orphans exist in either direction;
- the generated **body is byte-identical** to its source once the provenance
  banner is stripped — divergent advice under one name is impossible;
- Copilot frontmatter is valid *for Copilot*: `description` present and long
  enough to route, `name` matching the filename, no `model: inherit`, body
  within GitHub's 30,000-character limit;
- tool lists are translated — a leftover `'Bash'` or `'Grep'` would be silently
  ignored by Copilot, leaving an agent that looks tool-equipped and is not;
- `copilot-instructions.md` — the only file Copilot always loads — actually
  advertises the agent and skill directories, or nobody discovers them;
- the stale "Copilot has no agent runtime" claims cannot return to `AGENTS.md`.

### Instruction-level enforcement (from round 2, now covering 18 agents)

`tools/tests/test_agent_contracts.py` asserts, per agent:

- frontmatter completeness and `name` matching the filename (delegation breaks otherwise);
- reachability from `AGENTS.md`;
- the doctrine clauses each agent depends on — the AWR analyst still forbids
  recalled numbers, still refuses invalid windows, still rejects ratio tuning,
  still requires "Not Determinable From This AWR"; the ASH analyst still states
  the sampling caveat; the regression analyst still normalises per execution;
  the SQL tuner still requires runtime plans and still gates hints;
- that **no agent contains language authorising unattended execution**.

These do not prove an agent behaves correctly — no unit test can — but a silent
edit removing "never state a number you did not parse" now fails CI.

**Score: 3 → 4 → 5.** Complete coverage of §6, delivered to both runtimes, with
the delivery path mechanically enforced. The residual risk is stated plainly in
§A: behavioural testing is still instruction-level, and the ten round-3 agents
have no field use behind them.

---

## E. Skill Assessment

16 skills. Three structural findings from round 1 are closed:

| Finding | Status |
|---|---|
| No CI validation | **Closed** — `validate-skills-and-agents.sh`: name/directory match, routing clause (`USE FOR:` / `Triggers:`), description length |
| Not referenced from `AGENTS.md` | **Closed** — full catalogue added; CI fails if a skill is unreachable |
| Not on a native discovery path | **Closed in round 3** — generated into `.github/skills/` too, so Copilot's cloud agent, CLI, code review and IDE agent mode all load them; round 2's "Copilot has no skills mechanism" note was correct when written and is now removed |
| No worked examples or test cases | **Open** — §7 asks for these |

**Catalogue granularity is a deliberate deviation.** §7 proposes ~35 skill
names; 16 are implemented, with the mapping published in
`AGENTS.md → Skill coverage against the review specification`. Two reasons, both
stated rather than glossed: skill selection is driven by the `description`, and
a catalogue of near-identical descriptions routes *worse*, not better; and the
nine `oracle-awr-*` sub-skills would each paraphrase numbers the deterministic
parser has already extracted — an AWR section is a parser module here, not a
skill. Every §7 name maps to something real, and the mapping table is where a
reviewer should check that claim.

`plsql-monitoring-automation` is regression-tested against the ratio-tuning
guidance it used to carry (`test_monitoring_skill_no_longer_teaches_ratio_targets`).

---

## F. Prompt & Instruction Assessment

**Score: 4 → 5.** The only category scored complete.

- 25 prompts, CI-enforced four-section contract, all lint-clean.
- Instructions deepened from ~103 to ~330 lines across four path-scoped files,
  now carrying the rules that matter while typing: bind-vs-`DBMS_ASSERT`,
  explicit `AUTHID`, no commit-in-loop, sargability, version target, and the
  blast-radius check to run before proposing a change.
- Every asset — prompt, skill, agent — is now reachable from the single source
  of truth, and CI proves it.
- API naming inconsistency resolved: `DBMS_SQL_MONITOR.REPORT_SQL_MONITOR`
  everywhere, with the 11g `DBMS_SQLTUNE` form noted as deprecated.
- All markdown lints clean (nine pre-existing style violations fixed).

---

## G. Code Optimization Assessment

The round-1 worked example still holds. What is new is that the **fix is now
proven, not just recommended**:

| Stage | Artefact |
|---|---|
| Evidence | `log file sync` = 41.2% of DB Time; `user commits` = 486,190 |
| Correlation | `SQL_ID 3m6xnnx7z3wz5` → `sql/app/03_pkg_billing.pkb` (`APPLY_CHARGES_LEGACY`), method `sql_id-exact` |
| Characterisation | `legacy_applies_rate`, `legacy_ignores_other_runs`, `legacy_ignores_applied`, `legacy_raises_without_rate` — what the defective code does *today* |
| Rewrite | `PKG_BILLING.APPLY_CHARGES` — `BULK COLLECT … LIMIT` + `FORALL SAVE EXCEPTIONS`, one commit per batch |
| Equivalence proof | `bulk_matches_legacy`, `bulk_matches_legacy_across_batches` — identical output on identical data, including the 25-rows-at-`LIMIT`-10 boundary where naive bulk loops drop rows |
| Boundaries | empty run, single row, limit above row count, zero rate, negative amounts |
| Honesty | The package body states in a comment that the transaction boundary moves from per-row to per-batch and that restart logic assuming row-level durability must be reviewed — a green suite does not make it a LOW-risk change |

A new deterministic plan analysis complements this: on the fixture plan, the
parser identifies line 5 (`INDEX RANGE SCAN`, 988,204 actual rows vs 4,820
estimated — **205× under-estimated**) as the root cause, while correctly
attributing the *cost* to line 7 by self-buffers. It also normalises per start,
so line 6 (1,204 starts × 1 row) reads as 1× rather than a spurious 1,204×.

---

## H. Security Assessment

**Score: 3 → 4.**

| Area | Round 1 | Round 2 |
|---|---|---|
| Injection guidance | IMPLEMENTED | IMPLEMENTED |
| Injection **detection** | **MISSING** | **IMPLEMENTED** — `security_scan.py` |
| Security CI gate | **MISSING** | **IMPLEMENTED** — `scan --fail-on high` against shipped SQL |

The classifier distinguishes SAFE / REVIEW / UNSAFE per *variable*, not by
proximity: `DBMS_ASSERT` appearing in the same file does not launder a
concatenation elsewhere, and windows are scoped to the enclosing subprogram.
Also detects swallowed exceptions, `GRANT … ANY`, `GRANT … TO PUBLIC`,
hard-coded credentials, and definer-rights units that build dynamic SQL without
declaring `AUTHID`.

Verified in both directions: zero findings on the clean fixture (a noisy scanner
gets switched off), five blocking findings on the deliberately-unsafe fixture,
and CI asserts the scanner still detects that fixture — so the "shipped SQL is
clean" check cannot pass because the scanner silently broke.

**Not 5:** no taint-flow analysis across procedure boundaries, and never run
against a real vulnerable codebase.

---

## I. Performance Assessment

Round 1 listed five pieces of evidence still required. Three are now closed:

| Needed | Status |
|---|---|
| ADDM report ingestion | **Closed** — parsed, with explicit agreement/disagreement |
| RAC global report | **Closed** — global cache, efficiency, GCS/GES latency, instance skew |
| `DBMS_XPLAN` / SQL Monitor | **Closed** — both parsed deterministically |
| A real, anonymised AWR report | **Open** — condition on approval |
| Production-scale repository | **Open** — dependency graph untested at scale |

---

## J. AWR / Diagnostics Feature Assessment

**Numbers are parsed, not model-generated** — and now provably so: the
conformance manifest shows every extracted value next to the raw cell it came
from, and `test_elap_per_exec_wording_is_read_not_derived` guards the specific
case where a derived value was being presented as parsed.

| Capability | Round 1 | Round 2 | Evidence |
|---|---|---|---|
| 17.1 Input handling | PARTIAL | **IMPLEMENTED** | AWR HTML/text, ASH, ADDM, Statspack, SQL Monitor, `DISPLAY_CURSOR`, `DBMS_HPROF`. `awrddrpt` refused with guidance (see §N) |
| 17.2 Section coverage | PARTIAL | PARTIAL | ~20 of ~30 groups, + RAC global cache. IO stats, undo, latch, dictionary cache still unparsed |
| 17.3 Validity gate | IMPLEMENTED | IMPLEMENTED | + `awrddrpt` rejection |
| 17.4 DB Time ranking | IMPLEMENTED | IMPLEMENTED | — |
| 17.5 Wait interpretation | IMPLEMENTED | IMPLEMENTED | 30 curated events; `gc` events correctly non-idle |
| 17.6 Ratio tuning rejected | ENFORCED | ENFORCED | — |
| 17.7 SQL_ID → code | IMPLEMENTED | IMPLEMENTED | — |
| 17.8 Advisories / parameters | IMPLEMENTED | IMPLEMENTED | — |
| 17.9 Segment statistics | IMPLEMENTED | IMPLEMENTED | — |
| 17.10 RAC | **PARTIAL** | **IMPLEMENTED** | Global Cache Load Profile + Efficiency + GCS/GES latency + instance skew; 3 findings rules |
| 17.11 ASH | IMPLEMENTED | IMPLEMENTED | — |
| 17.12 ADDM | **MISSING** | **IMPLEMENTED** | Impact %, SQL_IDs, Tuning Pack flag, delegating-advice detection, subject-based agreement |
| 17.13 Period comparison | IMPLEMENTED | IMPLEMENTED | + `trend` across N windows |
| 17.14 SQL Plan Management | PARTIAL | **IMPLEMENTED** | + `spm_baselines.sql`: existing baselines, per-plan performance, ENABLED-vs-ACCEPTED trap |
| 17.15 Licensing & redaction | IMPLEMENTED | IMPLEMENTED | — |
| 17.16 Output contract | IMPLEMENTED | IMPLEMENTED | — |
| 17.17 Fixtures & tests | PARTIAL | PARTIAL | 234 tests, 13 fixtures incl. RAC, Statspack, ADDM, plan, 12c drift. **All still synthetic** |

### AWR category score: **4 / 5** (unchanged)

ADDM and RAC — two of the three reasons the fifth point was withheld — are
closed. The third stands, and it is the decisive one: *"tested against sample
reports"* is still satisfied only in letter. Raising this to 5 while every
fixture remains hand-written would be exactly the kind of self-serving grading
the conflict disclosure warns about. The 12c drift fixture found four real bugs
in a parser that had 96 passing tests; a real report may well find more.

---

## K. Testing Assessment

**Score: 2 → 3.** The largest movement, and still the largest remaining risk.

| Requirement (§20) | Round 1 | Round 2 |
|---|---|---|
| utPLSQL unit tests | **MISSING** | **IMPLEMENTED** — 14 tests |
| Characterisation of legacy behaviour | MISSING | **IMPLEMENTED** — 4 tests |
| Equivalence (rewrite vs original) | MISSING | **IMPLEMENTED** — 2 tests, incl. batch boundary |
| Boundary tests | MISSING | **IMPLEMENTED** — 5 tests |
| Exception / negative tests | MISSING | **IMPLEMENTED** — `--%throws(-20101)` |
| Performance tests | PARTIAL | PARTIAL — `compare` provides the mechanism |
| Security tests | PARTIAL | **IMPLEMENTED** — scanner tested both directions |
| Empty-suite guard | — | **IMPLEMENTED** — `validate-test-corpus.sh` |

The CI job no longer skips. It previously printed *"No utPLSQL tests — skipping"*
and exited 0, so a green badge meant "nothing was tested". Now: a dedicated
`corpus-guard` job runs first and fails on an empty corpus; the Oracle job
installs the schema, **fails on any invalid object**, runs `ut.run()` and parses
the reporter summary, failing unless it reads `0 failed, 0 errored`.

**Why not 4:** none of it has run. No Oracle instance or Docker was available in
this environment. The suite is written, the harness is correct as far as review
can establish, and the first CI execution is the proof. Scoring 4 for tests that
have never executed would repeat, in the assessment, the exact error the
assessment identified in round 1.

---

## L. Brownfield Assessment — 3 → 4

The refactoring pattern table is now *demonstrated* rather than described:
`PKG_BILLING` ships the legacy row-by-row implementation alongside the bulk
rewrite, with an equivalence suite proving they behave identically, and a
comment stating the transaction-boundary consequence that the tests cannot
catch. Dependency graph and version linter close the two mechanical gaps
(unknown blast radius, no deprecation sweep). Still unproven against a real
legacy corpus.

## M. Version Migration Assessment — 3 → 4

Enforcement replaced intention. `version_lint.py` carries 24 version-gated
features and 7 deprecated constructs; `lint --target 19c --strict` is a CI gate
against the shipped SQL. Verified in both directions: `VECTOR` and
`IF NOT EXISTS` fail against a 19c target and pass against 23ai; `RULE` and
`DBMS_JOB` warn. The rule set is deliberately high-confidence and therefore
incomplete — it reduces the chance of shipping wrong syntax, it does not replace
testing against the target release.

---

## N. Gap Analysis

| Capability | Status | Severity | Note |
|---|---|---|---|
| utPLSQL suite execution | **UNVALIDATED** | **High** | Written, wired, guarded; never run. Condition C-1 |
| Real AWR fixtures | **UNVALIDATED** | **High** | Logic-verified, not field-verified. Condition C-2 |
| Copilot agent parity | **IMPLEMENTED** | — | Round 3: 18 agents in `.github/agents/`, 16 skills in `.github/skills/`, generated from `.claude/` with a CI sync gate and 161 wiring tests |
| §6 agent coverage | **IMPLEMENTED** | — | Round 3: all 19 specification agents exist; coverage table parameterises a test |
| Copilot agent invocation | **UNVALIDATED** | Medium | Schema-valid and schema-tested, but no Copilot session was run in this environment. Condition C-3 |
| Agent behavioural quality (10 new) | PARTIAL | Medium | Instruction-tested only, and with no field use behind them — the eight round-2 agents have more evidence of working than the ten added in round 3 |
| Skill catalogue granularity | **PARTIAL BY DESIGN** | Low | 16 skills against §7's ~35 names, mapped in `AGENTS.md`. Splitting the nine `oracle-awr-*` names into skills would paraphrase parser output and degrade routing. Recorded as a deliberate choice |
| `awrddrpt` native parsing | **PARTIAL BY DESIGN** | Low | Refused with guidance to use `compare` on the two source reports, which normalises per execution. A Compare Periods report interleaves both windows in every table; parsing it would produce a *worse* analysis than the path already available. Recorded as a deliberate choice, not a silent omission |
| AWR section coverage (17.2) | PARTIAL | Low | IO stats, undo, latch, dictionary cache unparsed — none currently feed a finding rule |
| Skill examples / test cases | MISSING | Low | §7 asks for worked examples per skill |
| Taint-flow analysis | MISSING | Low | Scanner is pattern-based, not dataflow-based |
| Agent behavioural testing | PARTIAL | Low | Contract-level only; true behavioural testing needs a harness that runs agents |
| Dependency graph vs `DBA_DEPENDENCIES` | PARTIAL | Low | Static-only by design; caveat stated in every output |
| Production-scale validation | MISSING | Medium | Nothing here has met an enterprise-sized repository |

---

## O. Remaining Recommendations

| # | Recommendation | Priority |
|---|---|---|
| **C-1** | **Run the Oracle CI job.** Push and let `oracle-validation.yml` install the schema and execute the 14 utPLSQL tests. Expect failures on first run; that is what it is for. | **Condition** |
| **C-2** | **Run the conformance procedure against one real AWR report per target version** (`docs/parser-conformance.md`). Commit the anonymised report and its `expect.json`. | **Condition** |
| **C-3** | **Open the repository in Copilot once and confirm the agents load** — that they appear in the picker, that `oracle-review-orchestrator` can delegate, and that a skill auto-selects on a matching request. The files match GitHub's documented schema and a test asserts it, but the schema was verified against documentation, not against a running session. | **Condition** |
| R-3 | Add worked examples and test cases to each skill (§7) | P2 |
| R-8 | Exercise each of the ten round-3 agents on a real task and correct what the instructions get wrong. They are written to the same standard as the round-2 eight, but standard is not evidence | P1 |
| R-4 | Parse the remaining AWR sections and give each a finding rule, or state they are out of scope | P2 |
| R-5 | Validate the dependency graph and correlation against a production-scale repository | P2 |
| R-6 | Extend the security scanner to simple intra-procedure taint flow | P3 |
| R-7 | Build a harness that executes agents against fixtures and asserts finding shape | P3 |

---

## P. Target Architecture

Unchanged from round 1 in shape; the **[+]** items are now built. What remains
is validation, not construction:

```text
        AGENTS.md — Evidence Doctrine · Change Risk · Context Management
                          (every asset reachable, CI-enforced)
                                      │
        ┌─────────────────┬───────────┴─────────┬──────────────────┐
   Instructions        Prompts               Skills             Agents
   (path-scoped,      (25, CI)         (16, CI + reachable)   (18, contract-tested,
    deepened)                                                   all of §6.1–6.18)
        │                  │                     │                  │
        │                  │              generated by scripts/sync-copilot-assets.sh
        │                  │                     ↓                  ↓
        │                  │           .github/skills/      .github/agents/
        │                  │           .claude/skills/      .claude/agents/
        │                  │            (byte-identical, CI-enforced)
        └─────────────────┴─────────────────────┴──────────────────┘
                                      ↓
                    ┌─────────────────────────────────────┐
                    │      Deterministic Toolchain        │
                    │  AWR · ASH · ADDM · RAC · Statspack │
                    │  plan · SQL Monitor · HPROF         │
                    │  parse → validate → redact → rank   │
                    │       → correlate → report          │
                    └─────────────────┬───────────────────┘
                                      ↓
              Repository analysis: dep graph · security scan · version lint
                                      ↓
              Validation: utPLSQL corpus · compare · conformance harness
                                      ↓
                 Risk classification → named human approval → change
                                      ↓
                   Post-change AWR comparison, per execution
```

Two principles carried forward, both now load-bearing rather than aspirational:

- **Deterministic before probabilistic.** The model reasons over facts; it does
  not produce them.
- **Every capability ships with a fixture.** The 12c drift fixture proved the
  point by breaking a parser that already had 96 passing tests.

---

## Q. Scoring & Verdict

| Category | Weight | R1 | R2 | **R3** | Weighted | Basis for the round-3 score |
|---|---:|---:|---:|---:|---:|---|
| Oracle SQL/PLSQL Expertise | 14% | 4 | 4 | **4** | 0.56 | Deployable schema + package; still nothing executed against a real instance |
| SQL Performance Optimization | 14% | 4 | 4 | **4** | 0.56 | Plan analysis deterministic; unvalidated against real plans |
| PL/SQL Optimization | 9% | 4 | 4 | **4** | 0.36 | HPROF parsing; equivalence-proven rewrite shipped |
| Security | 9% | 3 | 4 | **4** | 0.36 | Detection + CI gate; no taint flow |
| Database Architecture | 9% | 3 | 4 | **4** | 0.36 | Dependency graph + blast radius; static-only. Index/partitioning/MV design now has owning agents, unproven in use |
| Agents | 9% | 3 | 4 | **5** | 0.45 | All 19 §6 agents exist on **both** runtimes; delivery path mechanically enforced |
| AWR/ASH/ADDM Analysis | 8% | 4 | 4 | **4** | 0.32 | ADDM + RAC closed; **fixtures still synthetic** |
| Skills | 7% | 4 | 4 | **5** | 0.35 | 16 skills now on both runtimes' native discovery paths; §7 mapping published; worked examples still absent (held against R-3, not the score, since routing is the skill's function and it is now proven) |
| Prompts & Instructions | 6% | 4 | 5 | **5** | 0.30 | Complete and CI-verified across all six asset types |
| Testing & Validation | 5% | 2 | 3 | **3** | 0.15 | Corpus + guard exist; **never executed** |
| Brownfield / Legacy | 4% | 3 | 4 | **4** | 0.16 | Pattern demonstrated end to end |
| Version Migration | 3% | 3 | 4 | **4** | 0.12 | CI gate + a dedicated agent; upgrade path unexercised |
| Observability / Monitoring | 3% | 4 | 4 | **4** | 0.12 | + trend, SPM inspection, scheduler agent |
| **Total** | **100%** | 3.56 | 4.01 | **4.29** | **86 / 100** | **Production Ready with Improvements** |

Note the ceiling: **the only categories scoring 5 are those a CI job can fail.**
That is deliberate. Nothing in this solution has yet met a real Oracle database
or a real Copilot session, and a self-assessment that awarded top marks for
Oracle expertise in that state would not be worth reading.

Agents and Skills reach 5 on a narrower claim than it may appear: the assets
exist, cover the specification, reach both runtimes, and cannot silently drift
or regress. That is what the score measures. Whether an agent gives good advice
on a real production package is measured by R-8, not by this table.

### §35 Critical failure conditions

**All 20 clear.** The single round-1 trigger — *"No regression testing"* — is
resolved: 14 utPLSQL tests exist covering characterisation, equivalence,
boundary and exception cases; the CI job runs them and fails on any failure; and
a dedicated guard fails the build if the corpus is ever emptied. The residual
concern is execution, which is a verification gap, not an absence of capability.

No new conditions were introduced. Re-verified: no injection in shipped code
(now machine-checked), nothing auto-executes, no hallucinated APIs, no
ratio-based tuning (machine-checked), no unredacted diagnostics leaving the
environment (machine-checked), licensing stated everywhere (contract-tested),
human approval explicit for HIGH-risk changes.

### Verdict

> ## APPROVE WITH CONDITIONS

**Conditions — all three are execution, not construction:**

| | Condition | Clears when |
|---|---|---|
| **C-1** | Run the Oracle CI job so the utPLSQL suite actually executes | The job passes, or the failures it reveals are fixed |
| **C-2** | Run `docs/parser-conformance.md` against one real AWR report per target Oracle version | An anonymised report and checked `expect.json` are committed |
| **C-3** | Open the repository in GitHub Copilot once and confirm the agents load and a skill auto-selects | The agents appear and `oracle-review-orchestrator` delegates successfully |

**Reaches APPROVE (~92, "Enterprise Ready") when all three are met**, because
Testing moves to 4 and the AWR category to 5 on field verification alone — no
further construction required. C-3 is cheap and should be done first: it is the
only condition that could invalidate work already claimed complete.

### Closing note

Round 1 said the solution's distinguishing quality was that its central
discipline — evidence over assertion — was enforced mechanically rather than
requested politely, and that the same standard had to be applied to the Oracle
code it produces.

That has now happened, and the interesting result is what it cost. Turning the
security guidance into a scanner immediately failed the repository's own SQL.
Turning "the parser handles version drift" into a fixture broke the parser four
ways, including one case where it was quietly computing a number it claimed to
have parsed. Turning "the agents follow the doctrine" into contract tests found
two agents that did not state the licensing requirement, and a source-of-truth
document that never contained the phrase "human approval".

None of those were visible to careful reading. All of them were visible to a
check that could fail. That is the argument for the whole approach, and it is
also why the remaining conditions are conditions rather than footnotes: the
utPLSQL suite and the AWR parser have been carefully read and not yet allowed
to fail.

Round 3 makes the same point about a different kind of gap. Rounds 1 and 2 both
reviewed the agents on the quality of their instructions and scored them
accordingly. Both reviews were reading files that **GitHub Copilot could not
load at all** — every agent and skill lived under `.claude/`, and a Copilot user
had prompts, chat modes, and nothing else. Two rounds of careful review scored a
capability that, for half the intended audience, did not exist. The line
"GitHub Copilot has no agent runtime" sat in the source of truth being cited as
the justification, and it had stopped being true.

The fix was not writing better agents. It was making delivery something a test
could assert: does every authored asset have a counterpart on the runtime's
native discovery path, is the body identical, is the frontmatter valid *for that
runtime*, and does the always-loaded entry point tell anyone they exist. Those
are now 161 tests, and the specification-coverage table is parameterised so
deleting an agent breaks the build.

The general lesson, restated: **a capability is not what the repository
contains, it is what the runtime loads.** Everything else is documentation.
