<<<<<<< HEAD
# DBOracleIQ
Oracle Database Optimization
=======
# GitHub Copilot — Oracle PL/SQL Optimization Starter Pack

A ready-to-use configuration that turns **GitHub Copilot** and **Claude** into
expert Oracle Database developers, DBAs, and performance engineers. It ships a
shared standards document, a task-specific prompt library, chat modes, skills,
specialised agents — and a **deterministic AWR/ASH diagnostics toolchain** so
performance findings come from parsed evidence rather than model recall.

## Repository layout

```text
├── AGENTS.md                       # ★ Single source of truth (read by BOTH tools)
├── CLAUDE.md                       # Pointer to AGENTS.md + Claude-only assets
├── .github/
│   ├── copilot-instructions.md     # Pointer to AGENTS.md (Copilot native path)
│   ├── agents/                      # 18 Copilot custom agents (*.agent.md) — generated
│   ├── skills/                      # 16 Copilot agent skills (*/SKILL.md) — generated
│   ├── instructions/                # Path-scoped rules (plsql, tests, packages, migrations)
│   ├── prompts/                     # Prompt library (*.prompt.md, with frontmatter)
│   ├── chatmodes/                   # Chat modes (dba-diagnostics, plsql-tuning)
│   └── workflows/                   # CI: markdown-lint, validate-docs,
│                                    #     oracle-validation, diagnostics-toolchain
├── .claude/                         # ★ Authored source for skills and agents
│   ├── skills/                      # 16 task-routed skills (*/SKILL.md)
│   └── agents/                      # 18 specialised Oracle agents incl. the orchestrator
├── tools/
│   ├── oracle_diag/                 # ★ Deterministic diagnostics toolchain (stdlib only)
│   └── tests/                       # Test suite + AWR/ASH/plan fixtures, incl. negatives
├── scripts/
│   ├── sync-copilot-assets.sh           # Generates .github/agents + .github/skills
│   ├── validate-prompt-frontmatter.sh   # CI: prompt YAML frontmatter
│   ├── validate-prompt-structure.sh     # CI: prompt section contract
│   ├── validate-skills-and-agents.sh    # CI: skill/agent contract, both runtimes
│   └── validate-test-corpus.sh          # CI: fails if the utPLSQL corpus is empty
├── sql/
│   ├── app/                        # Deployable schema + PKG_BILLING (code under test)
│   ├── tests/                      # utPLSQL suites (characterisation, equivalence, boundary)
│   ├── diagnostics/                # ASH/AWR/SPM evidence queries for a live database
│   └── validation/                 # Self-contained SQL fixtures run in CI
└── docs/
    ├── copilot-playbook.md          # How-to guide
    ├── parser-conformance.md        # Validating the AWR parser against your own reports
    └── TODO.md                      # Open work: blocking items, verification, enhancements
```

## How the two tools share configuration

| What | GitHub Copilot loads | Claude loads |
|------|----------------------|--------------|
| Core standards | `.github/copilot-instructions.md` → `AGENTS.md` | `CLAUDE.md` → `AGENTS.md` |
| Path-scoped rules | `.github/instructions/*.instructions.md` | `AGENTS.md` |
| Prompts | `.github/prompts/*.prompt.md` | `.github/prompts/*.prompt.md` (attach) |
| Chat modes | `.github/chatmodes/*.chatmode.md` | *(agents cover this)* |
| Skills | `.github/skills/*/SKILL.md` | `.claude/skills/*/SKILL.md` |
| Agents | `.github/agents/*.agent.md` | `.claude/agents/*.md` |
| Diagnostics toolchain | `tools/oracle_diag` (run it) | `tools/oracle_diag` (run it) |

Both Copilot and Claude read **`AGENTS.md`** natively, so it holds all the real
content; the other instruction files are thin pointers so nothing is missed on
either tool's native discovery path.

**Skills and agents are authored once and generated for both runtimes.** The
`.claude/` copies are the source; `scripts/sync-copilot-assets.sh` produces the
`.github/` copies, translating the agent tool list to Copilot's aliases. CI runs
`sync-copilot-assets.sh --check` and fails on drift, so the same named agent can
never give a Copilot user different advice from a Claude user.

```bash
# after editing anything under .claude/skills or .claude/agents
bash scripts/sync-copilot-assets.sh
bash scripts/validate-skills-and-agents.sh
```

## Evidence-first performance work

Two rules in [`AGENTS.md`](AGENTS.md) override everything else:

- **[Evidence & Diagnostics Doctrine](AGENTS.md#evidence--diagnostics-doctrine)** —
  DB Time is the ranking currency; ratios (Buffer Hit %, Soft Parse %) are never
  evidence; AWR numbers are **parsed, never recalled**; an unrepresentative
  window is refused, not analysed.
- **[Change Risk & Approval](AGENTS.md#change-risk--approval)** — nothing
  destructive is executed, and HIGH-risk changes require named human approval.

A raw AWR report is 1–20 MB. Reading one into a model context is expensive,
lossy and invites invented numbers, so the toolchain does the arithmetic:

```bash
cd tools

# Parse → validate the window → redact → rank by DB Time → correlate SQL_ID to file:line
python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo .. --format md

# Did the database get slower, or did the workload get bigger?
python -m oracle_diag compare before.html after.html --repo ..

# Spikes and blocking chains that AWR averaged away
python -m oracle_diag ash ashrpt_1_48120_48121.html
```

It exits `2` and refuses to recommend anything when the window cannot support
conclusions (instance restart, 24h window, idle instance, wrong period). See
[`tools/README.md`](tools/README.md).

## Usage

Once the repo is open in an editor with Copilot and/or Claude enabled, the shared
standards in `AGENTS.md` apply to **every** interaction automatically — you never
attach them. Reach for the task-specific assets below when you want a focused
expert lens.

### GitHub Copilot

| Asset | How to invoke | When to use |
|-------|---------------|-------------|
| **Custom instructions** | Automatic — always on | Baseline standards for every chat / completion in this repo |
| **Path-scoped instructions** | Automatic when you edit a matching file | Extra rules for `*.sql` / `*.pks` / `*.pkb`, tests, packages, migrations |
| **Agents** (`.github/agents/*.agent.md`) | Select the custom agent, or name it in chat | An Oracle specialist with its own tool set and remit — 18 of them; start with `oracle-review-orchestrator` |
| **Skills** (`.github/skills/*/SKILL.md`) | Automatic — selected when your request matches | Hands-free routing to the right domain procedure |
| **Prompts** (`.github/prompts/*.prompt.md`) | Copilot Chat → type `/` and pick the prompt, or attach the file with the `+` icon | Force a specific expert lens for one task (tuning, code review, MV design…) |
| **Chat modes** (`.github/chatmodes/*.chatmode.md`) | Chat mode dropdown → select `dba-diagnostics` or `plsql-tuning` | Switch the whole session's persona + tool set for a work stream |

**Agent example** — a full review with a verdict:

1. Select the **`oracle-review-orchestrator`** agent.
2. > "Review `PKG_BILLING` — here is last night's AWR. What do we fix first?"
3. It engages the specialists the request needs (AWR → code → security →
   regression plan), reconciles their findings, ranks by % of DB Time, classifies
   each change's risk, and returns one verdict —
   `APPROVE | APPROVE WITH CONDITIONS | REQUEST CHANGES | BLOCK`.

**Prompt example** — tune a slow query:

1. Open Copilot Chat.
2. Type `/sql-query-tuning` (or attach `.github/prompts/sql-query-tuning.prompt.md`).
3. Select the slow SQL in your editor and add context:
   > "Tune this. Full scan on `TRANSACTIONS` (50M rows), filter by last month + `status='FAILED'`."
4. Copilot replies with baseline → root cause → refactored SQL → index/stats → verification.

**Chat-mode example** — investigate a slowdown without touching code:

1. Open the chat-mode dropdown and pick **dba-diagnostics** (read-only).
2. > "The DB was slow between 14:00–15:00 yesterday — find the top waits and any blocking."
3. It runs `oracle_diag` over the AWR/ASH evidence and returns Symptom → Evidence
   (citing the report section) → Root cause → Recommended action (as commands to
   review) → How to verify → what the evidence *cannot* tell you.

**AWR example** — a real slowdown, end to end:

```bash
cd tools
python -m oracle_diag analyze ../diagnostics/awrrpt_1_48120_48121.html \
    --repo .. --problem-window '2026-08-10 09:00..2026-08-10 10:00'
```

Then ask: *"Work through this output — what do we fix first?"* You get findings
ranked by % of DB Time, each traced to `file:line`, with risk, confidence and
the validation that would prove the fix.

> Prompts are one-shot lenses you invoke per task; chat modes persist across the
> session and also constrain which tools Copilot may use.

### Claude / Claude Code

| Asset | How to invoke | When to use |
|-------|---------------|-------------|
| **CLAUDE.md → AGENTS.md** | Automatic | Same baseline standards as Copilot |
| **Agents** (`.claude/agents/*.md`) | Delegated by task | The same 18 specialists Copilot gets: code analysis, SQL, PL/SQL, bulk, index, partitioning, MV, security, transactions, error handling, diagnostics, scheduler, legacy, migration, AWR, ASH, regression, orchestrator |
| **Skills** (`.claude/skills/*/SKILL.md`) | Matched from your request | Hands-free routing to the right domain guidance |
| **Prompts** (`.github/prompts/*.prompt.md`) | Attach the file | Force one specific expert lens |

Describe the task ("review this package", "analyse this AWR", "migrate this from
12c to 23ai") and the matching skill or agent takes over. The
**oracle-review-orchestrator** agent sequences the specialists and owns the
final verdict.

### Choosing the right asset

- **Just want good code by default?** Do nothing — `AGENTS.md` is always active.
- **Focused task, one shot?** A **prompt**.
- **A whole work stream in one persona?** A **chat mode**.
- **Let the agent pick?** **Skills** (auto-matched).
- **A performance question with real evidence?** Run **`oracle_diag`** first.

See [docs/copilot-playbook.md](docs/copilot-playbook.md) for worked scenarios and
the full prompt / skill catalog.

## Continuous integration

Four workflows guard quality (they run only when this folder is the repository
root — see the note below):

| Workflow | Checks |
|----------|--------|
| `markdown-lint.yml` | Markdown style across all `*.md` |
| `validate-docs.yml` | Prompt frontmatter + section structure, the skill/agent contract on **both** runtimes, Copilot-catalogue sync (`sync-copilot-assets.sh --check`), and broken links |
| `oracle-validation.yml` | Compiles `sql/validation/*.sql` against Oracle 23ai Free and proves the MV is FAST-refreshable via `DBMS_MVIEW.EXPLAIN_MVIEW`; runs utPLSQL tests under `sql/tests/` if present |
| `diagnostics-toolchain.yml` | `oracle_diag` test suite on Python 3.9 + 3.12; asserts the output contract, that an unrepresentative window is **refused**, and that no unredacted sensitive content reaches the model-facing pack |

> **Note:** GitHub Actions only runs workflows from the **repository root's**
> `.github/workflows/`. If this pack lives as a subdirectory of a larger repo,
> the workflows are inert until it becomes its own repository (or the jobs are
> lifted to the root).

---

*Last Updated: Aug 2026*
*Version: 3.0.0*  
*Maintained by: @Vivek Bhardwaj*
>>>>>>> e0bb40b (Initial Code for OtacleDBIQ)
