# CLAUDE.md

The Oracle PL/SQL development, optimization, security and diagnostics standards
for this repository live in **[AGENTS.md](AGENTS.md)** — the single source of
truth, read natively by both Claude and GitHub Copilot.

Follow everything in `AGENTS.md`. Two sections govern all other guidance:

- **[Evidence & Diagnostics Doctrine](AGENTS.md#evidence--diagnostics-doctrine)** —
  DB Time is the ranking currency, ratios are not evidence, AWR numbers are
  parsed and never recalled, unrepresentative windows are refused.
- **[Change Risk & Approval](AGENTS.md#change-risk--approval)** — nothing
  destructive is executed; HIGH-risk changes require named human approval.

## Assets

| Asset | Location | How it loads |
|---|---|---|
| Specialised agents (18) | [`.claude/agents/`](.claude/agents/) | Delegated by task — start with `oracle-review-orchestrator`, which sequences the rest. Full roster in [AGENTS.md → Agent Catalogue](AGENTS.md#-agent-catalogue) |
| Skills (16) | [`.claude/skills/`](.claude/skills/) | Matched by task description — see the catalogue in [AGENTS.md → Skill Catalogue](AGENTS.md#-skill-catalogue) |
| Prompts (25) | [`.github/prompts/`](.github/prompts/) | Attach for a specific expert lens |
| Diagnostics toolchain | [`tools/oracle_diag/`](tools/oracle_diag/) | Run it; do not read AWR reports into context |
| Diagnostics SQL | [`sql/diagnostics/`](sql/diagnostics/) | Copy-runnable ASH/AWR evidence queries |

## These assets are shared with GitHub Copilot

`.claude/agents/` and `.claude/skills/` are the **authored source**. The Copilot
copies under `.github/agents/` and `.github/skills/` are generated from them.
After editing any agent or skill, regenerate and validate:

```bash
bash scripts/sync-copilot-assets.sh
bash scripts/validate-skills-and-agents.sh
```

Never edit anything under `.github/agents/` or `.github/skills/` directly — it
is overwritten, and `sync-copilot-assets.sh --check` fails the build on drift.
A new agent or skill must also be named in `AGENTS.md`, or CI rejects it as
unreachable.

## Before answering any performance question

1. Ask what evidence exists (AWR/ASH report, runtime plan, or none).
2. If an AWR/ASH file exists, run `python -m oracle_diag analyze …` from
   `tools/` — never paste the report into context.
3. If no evidence exists, say so, name what to capture, and label every
   performance statement `Requires runtime validation.`
4. Recommend; do not execute. Emit DDL/DML for human review.
