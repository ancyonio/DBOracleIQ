#!/usr/bin/env bash
# Seed the OracleOptIQ backlog as GitHub issues, once.
#
# The backlog came out of the round-3 readiness assessment. `docs/TODO.md` is
# the durable copy; this script only moves it into the issue tracker so the work
# is assignable. It is disposable — delete it after a successful run.
#
#   bash scripts/seed-backlog-issues.sh --dry-run   # print what would be created
#   bash scripts/seed-backlog-issues.sh             # create the issues
#
# Requires the GitHub CLI (https://cli.github.com), authenticated:
#   gh auth login
#
# Run from the repository root. Safe to re-run: an issue whose exact title
# already exists is skipped rather than duplicated.
set -uo pipefail

DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

# A dry run only prints; it must work on a machine without the CLI, so the
# preview is available before deciding to install anything.
if [ "$DRY_RUN" -eq 0 ]; then
  if ! command -v gh >/dev/null 2>&1; then
    echo "error: the GitHub CLI ('gh') is not installed or not on PATH." >&2
    echo "       Install it from https://cli.github.com, run 'gh auth login', then re-run." >&2
    echo "       To preview the issues without installing anything:" >&2
    echo "         bash scripts/seed-backlog-issues.sh --dry-run" >&2
    exit 1
  fi
  if ! gh auth status >/dev/null 2>&1; then
    echo "error: gh is installed but not authenticated. Run: gh auth login" >&2
    exit 1
  fi
fi

# Labels are created if missing; gh errors harmlessly when one already exists.
ensure_label() {
  [ "$DRY_RUN" -eq 1 ] && return 0
  gh label create "$1" --color "$2" --description "$3" >/dev/null 2>&1 || true
}

ensure_label "blocking"     "b60205" "Fails the build; fix before the first push"
ensure_label "verification" "0e8a16" "Built but never executed; a condition on approval"
ensure_label "enhancement"  "1d76db" "Real gap, not blocking"
ensure_label "P1"           "d93f0b" "Do next"
ensure_label "P2"           "fbca04" "Should do"
ensure_label "P3"           "c2e0c6" "Nice to have"

created=0
skipped=0

# create_issue <title> <labels-csv> <body>
create_issue() {
  local title="$1" labels="$2" body="$3"

  if [ "$DRY_RUN" -eq 1 ]; then
    echo "── would create ─────────────────────────────────────────────"
    echo "title:  $title"
    echo "labels: $labels"
    echo "$body" | sed 's/^/        /'
    echo
    created=$((created + 1))
    return 0
  fi

  # Re-running must not litter the tracker with duplicates.
  if gh issue list --state all --search "\"$title\" in:title" \
       --json title --jq '.[].title' 2>/dev/null | grep -qxF "$title"; then
    echo "skip   (already exists): $title"
    skipped=$((skipped + 1))
    return 0
  fi

  if gh issue create --title "$title" --label "$labels" --body "$body" >/dev/null; then
    echo "create: $title"
    created=$((created + 1))
  else
    echo "::error::failed to create: $title" >&2
    return 1
  fi
}

# --- Blocking ---------------------------------------------------------------

create_issue "B-1: Resolve the committed merge-conflict markers in README.md" \
  "blocking,P1" \
'`README.md` carries conflict markers committed during the in-progress rebase:

- line 1 `<<<<<<< HEAD`
- line 4 `=======`
- line 214 `>>>>>>> e0bb40b (Initial Code for OtacleDBIQ)`

It is the only markdownlint failure in the repository (6 issues in 1 file of
110), so `markdown-lint.yml` fails on the first push.

**Resolution:** the HEAD side is the two-line GitHub stub; the incoming side is
the full README. Keep the full content, decide whether the repository title
should be `DBOracleIQ` or the current heading.

**Verify:** `npx markdownlint-cli2 "**/*.md" "#node_modules"` reports 0 issues.'

create_issue "B-2: Commit .gitattributes and renormalise line endings to LF" \
  "blocking,P1" \
'`git init` with the Windows default `core.autocrlf=true` checked the entire
tree out as CRLF. bash on `ubuntu-latest` rejects a CRLF script —
`$'"'"'\r'"'"': command not found` on line 1 — so **all five validation scripts die
before checking anything**, and `oracle-validation.yml` would feed CRLF
`.pks`/`.pkb` to sqlplus.

`.gitattributes` is already written and pins LF for `*.sh`, `*.py`, `*.sql`,
`*.md`, `*.yml` and the Oracle source extensions, while leaving
`tools/tests/fixtures/**` untouched (those are parsed at exact offsets).

**Resolution:**

```bash
git add .gitattributes
git add --renormalize .
git commit -m "Pin line endings to LF for the Linux CI runner"
```

**Verify:** `file scripts/*.sh` reports no CRLF, and
`bash scripts/sync-copilot-assets.sh --check` passes without relying on
`--strip-trailing-cr`.

Caught by the Copilot sync gate on its first run after the checkout —
`test_line_endings_are_pinned_for_the_linux_ci_runner` asserts the policy stays.'

create_issue "B-3: Decide the fate of LICENSE.md (deleted, unstaged)" \
  "blocking,P3" \
'`LICENSE.md` is deleted in the working tree but the deletion is unstaged, so
the repository is in an ambiguous state mid-rebase.

**Resolution:** either `git checkout -- LICENSE.md` to restore it, or
`git rm LICENSE.md` to make the removal intentional. If the project is to be
published, restore or replace it — a repository with no licence is
all-rights-reserved by default.'

# --- Verification conditions ------------------------------------------------

create_issue "C-3: Confirm the 18 agents and 16 skills load in GitHub Copilot" \
  "verification,P1" \
'**The cheapest condition, and the only one that could invalidate work already
treated as complete — do it first.**

`.github/agents/*.agent.md` and `.github/skills/*/SKILL.md` match GitHub'"'"'s
documented schema, and `tools/tests/test_copilot_wiring.py` (162 tests) asserts
it: `description` present, `name` matching the filename, no `model: inherit`,
body under 30,000 characters, tool aliases translated to
`read`/`search`/`execute`/`edit`/`agent`.

That schema was verified against documentation, **not against a running Copilot
session**. Claude Code registering the same agents live is not evidence for
Copilot — the two runtimes use different discovery paths.

**Acceptance:**

- [ ] The agents appear in the Copilot agent picker
- [ ] `oracle-review-orchestrator` can delegate to another agent
- [ ] A skill auto-selects on a matching request (e.g. ask about an AWR report
      and confirm `oracle-awr-analysis` engages)
- [ ] No skill appears twice (see R-9)'

create_issue "C-1: Run the Oracle CI job so the utPLSQL suite actually executes" \
  "verification,P1" \
'The 14 utPLSQL tests are written, wired and guarded — and have **never run**.
No Oracle instance or Docker was available in the authoring environment.

`oracle-validation.yml` installs the schema against Oracle 23ai Free, fails on
any invalid object, runs `ut.run()` and parses the reporter summary, failing
unless it reads `0 failed, 0 errored`. A `corpus-guard` job runs first and fails
on an empty corpus, so a skip can no longer masquerade as a pass.

Coverage: 4 characterisation, 2 equivalence (including the 25-rows-at-`LIMIT`-10
boundary where naive bulk loops drop rows), 5 boundary, and negative tests via
`--%throws(-20101)`.

**Expect failures on the first run — that is what it is for.**

**Acceptance:** the job passes, or the failures it reveals are fixed.
Clearing this moves the Testing & Validation category from 3 to 4.'

create_issue "C-2: Validate the AWR parser against a real report per target version" \
  "verification,P2" \
'Every diagnostics fixture is currently **synthetic**. The parser is
logic-verified, not field-verified.

This is not hypothetical: the hand-written 12c drift fixture found four real
parser bugs in code that already had 96 passing tests — including one where a
value was silently *derived* while being presented as *parsed*, which is exactly
the failure the whole solution exists to prevent. A real report may find more.

**Procedure:** `docs/parser-conformance.md`.

```bash
cd tools && python -m oracle_diag conformance <real-report.html>
```

**Acceptance:** for each target Oracle version, an anonymised report and a
checked `expect.json` are committed as fixtures.
Clearing this moves the AWR/ASH/ADDM category from 4 to 5.'

# --- Enhancements -----------------------------------------------------------

create_issue "R-8: Field-test the ten round-3 agents on real tasks" \
  "enhancement,P1" \
'The ten agents added in round 3 — code analyst, bulk processing, index,
partitioning, materialized view, transaction, error handling, diagnostics,
scheduler, version migration — are **instruction-tested, not behaviour-tested**.

Their frontmatter, tool translation, size limits, doctrine phrases and
reachability are all asserted mechanically. What they actually *produce* in a
session is not, and no unit test can assert it. They have no field use behind
them, unlike the eight that preceded them.

**Acceptance:** each agent has been run on at least one real task, and whatever
its instructions got wrong has been corrected in the `.claude/` source (then
`bash scripts/sync-copilot-assets.sh`).'

create_issue "R-3: Add worked examples and test cases to each skill" \
  "enhancement,P2" \
'The review specification asks for worked examples and test cases per skill; the
16 skills carry procedure and triggers but no reference example.

**Acceptance:** each `SKILL.md` gains a worked example with input and expected
output shape. Keep the skill body focused — link out to a `references/` file in
the skill directory if it grows (the sync script already copies supplementary
files to the Copilot side).'

create_issue "R-4: Parse the remaining AWR sections, or declare them out of scope" \
  "enhancement,P2" \
'Section coverage is ~20 of ~30 groups. Unparsed: IO stats (by function, by
tablespace, by file), undo statistics, latch statistics, dictionary cache.

None currently feeds a finding rule, so the gap is honest rather than hidden —
but the specification lists them.

**Acceptance:** each section is either parsed *with a finding rule that uses it*
and a fixture assertion, or explicitly documented as out of scope. Parsing a
section that no rule consumes adds surface area without adding analysis.'

create_issue "R-5: Validate dependency graph and SQL_ID correlation at production scale" \
  "enhancement,P2" \
'The object dependency graph, blast-radius calculation and `SQL_ID`-to-code
correlation have only ever run against this repository'"'"'s own small `sql/` tree
and the test fixtures.

This is the single untested claim behind "works with large enterprise
repositories".

**Acceptance:** run `graph`, `index` and `analyze --repo` against a real
enterprise Oracle codebase; record correlation hit rate, unmatched-SQL rate and
wall-clock time; fix or document what breaks.'

create_issue "R-9: Confirm Copilot does not load each skill twice" \
  "enhancement,P2" \
'GitHub documents `.github/skills`, `.claude/skills` and `.agents/skills` as
valid project skill directories. This repository has skills in the first two —
identical `name` and identical content, by design.

If Copilot scans more than one path it will see each skill twice. Almost
certainly deduplicated by name, as custom agents are, but **unconfirmed**.

**Acceptance:** confirm in a Copilot session whether skills appear once or
twice. If twice, restrict the sync in `scripts/sync-copilot-assets.sh` to a
single path and update `AGENTS.md → Solution Wiring`.

Cheap to check alongside C-3.'

create_issue "R-6: Extend the security scanner to intra-procedure taint flow" \
  "enhancement,P3" \
'`security_scan.py` classifies SAFE / REVIEW / UNSAFE per variable, scoped to the
enclosing subprogram — so a `DBMS_ASSERT` elsewhere in the file cannot launder a
concatenation. It is still **pattern-based, not dataflow-based**.

It will miss injection where the tainted value passes through an intermediate
variable or a helper procedure before reaching the dynamic SQL.

**Acceptance:** simple intra-procedure taint propagation, with a fixture that
the current scanner misses and the new one catches. Keep the false-positive rate
near zero — a noisy scanner gets switched off, which is worse than a narrow one.'

create_issue "R-7: Build a harness that runs agents against fixtures" \
  "enhancement,P3" \
'Agent testing is contract-level: `test_agent_contracts.py` asserts the doctrine
phrases are present, `test_copilot_wiring.py` asserts the assets are delivered.
Neither runs an agent.

A harness that executes an agent against a fixture (an AWR report plus a repo
snapshot) and asserts the *shape* of the findings — ranked by % of DB Time,
every finding carrying evidence/risk/confidence/validation, a
"Not Determinable" section present — would make R-8 repeatable instead of
manual.

**Acceptance:** at least the AWR, ASH and security agents run against fixtures
in CI with shape assertions.'

create_issue "R-10: Add prompt files for the four agent domains that lack one" \
  "enhancement,P3" \
'Four round-3 agent domains have an agent and a skill but no dedicated
`.github/prompts/*.prompt.md`:

- partitioning (`oracle-partitioning-advisor`)
- transactions / concurrency (`oracle-transaction-analyst`)
- error handling (`oracle-error-handling-reviewer`)
- scheduler (`oracle-scheduler-analyst`)

Adjacent prompts cover them loosely — `ddl-schema-management`,
`dcl-and-tcl-operations`, `debugging-and-security`, `advanced-db-objects` — so
this is parity, not a capability gap.

**Acceptance:** four new prompt files passing the CI section contract
(`Goal`, `Act as`, `User Input Needed`, `Example Prompt to Copilot`) plus
frontmatter with a `mode` and a description of at least 20 characters. Verify:

```bash
bash scripts/validate-prompt-frontmatter.sh
bash scripts/validate-prompt-structure.sh
```

Then add them to the prompt tables in `AGENTS.md` and
`docs/copilot-playbook.md`.'

# ---------------------------------------------------------------------------

echo
if [ "$DRY_RUN" -eq 1 ]; then
  echo "Dry run: $created issue(s) would be created. Re-run without --dry-run."
else
  echo "Done: $created created, $skipped already existed."
  echo "This script is disposable — delete it once the issues are in place."
fi
