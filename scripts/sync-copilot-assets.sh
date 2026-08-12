#!/usr/bin/env bash
# Generate the GitHub Copilot agent and skill catalogues from the .claude/
# sources, so both runtimes are driven by one authored copy.
#
# Why generate rather than duplicate: Copilot reads
# `.github/agents/*.agent.md` and `.github/skills/<name>/SKILL.md`; Claude Code
# reads `.claude/agents/*.md` and `.claude/skills/<name>/SKILL.md`. Two
# hand-maintained copies drift, and a drifted agent is worse than a missing one
# — it looks authoritative while giving different advice to Copilot users than
# to Claude users. The sources of truth are the `.claude/` files; everything
# under `.github/agents/` and `.github/skills/` is generated.
#
#   bash scripts/sync-copilot-assets.sh            # regenerate in place
#   bash scripts/sync-copilot-assets.sh --check    # CI: fail if out of date
#
# Run from the repository root.
set -uo pipefail

CLAUDE_AGENTS=".claude/agents"
CLAUDE_SKILLS=".claude/skills"
COPILOT_AGENTS=".github/agents"
COPILOT_SKILLS=".github/skills"

CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

if [ "$CHECK_ONLY" -eq 1 ]; then
  OUT_ROOT="$(mktemp -d)"
  trap 'rm -rf "$OUT_ROOT"' EXIT
  OUT_AGENTS="$OUT_ROOT/agents"
  OUT_SKILLS="$OUT_ROOT/skills"
else
  OUT_AGENTS="$COPILOT_AGENTS"
  OUT_SKILLS="$COPILOT_SKILLS"
fi
mkdir -p "$OUT_AGENTS" "$OUT_SKILLS"

fail=0
shopt -s nullglob

# Everything between the first two '---' lines.
frontmatter() { awk 'NR==1{next} /^---[[:space:]]*$/{exit} {print}' "$1"; }
# Everything after the closing '---'.
body() { awk 'NR==1{next} !seen && /^---[[:space:]]*$/{seen=1;next} seen' "$1"; }

# Claude tool names -> Copilot tool aliases (execute, read, edit, search,
# agent, web, todo). Order is preserved and duplicates collapsed: Grep and Glob
# are both `search`.
map_tools() {
  local csv="$1" out=() t alias
  IFS=',' read -ra parts <<<"$csv"
  for t in "${parts[@]}"; do
    t="$(tr -d '[:space:]' <<<"$t")"
    case "$t" in
      Read|NotebookRead)      alias="read" ;;
      Grep|Glob)              alias="search" ;;
      Bash)                   alias="execute" ;;
      Edit|Write|NotebookEdit) alias="edit" ;;
      Agent|Task)             alias="agent" ;;
      WebFetch|WebSearch)     alias="web" ;;
      TodoWrite)              alias="todo" ;;
      "")                     continue ;;
      *)                      alias="$(tr '[:upper:]' '[:lower:]' <<<"$t")" ;;
    esac
    # shellcheck disable=SC2076
    [[ " ${out[*]:-} " == *" $alias "* ]] || out+=("$alias")
  done
  local joined="" a
  for a in "${out[@]:-}"; do
    [ -z "$a" ] && continue
    joined="${joined:+$joined, }'$a'"
  done
  printf '[%s]' "$joined"
}

# --- Agents ----------------------------------------------------------------
agent_count=0
for src in "$CLAUDE_AGENTS"/*.md; do
  base="$(basename "$src" .md)"
  fm="$(frontmatter "$src")"

  # Copied verbatim rather than re-serialised: the source lines are already
  # valid YAML, and re-quoting a description containing ':' or quotes is how a
  # generator silently corrupts one.
  name_line="$(grep -m1 -E '^name:' <<<"$fm")"
  desc_line="$(grep -m1 -E '^description:' <<<"$fm")"
  tools_csv="$(grep -m1 -E '^tools:' <<<"$fm" | sed -E 's/^tools:[[:space:]]*//')"

  if [ -z "$name_line" ] || [ -z "$desc_line" ]; then
    echo "::error file=$src::cannot generate a Copilot agent without 'name:' and 'description:'"
    fail=1
    continue
  fi

  dest="$OUT_AGENTS/$base.agent.md"
  {
    echo "---"
    echo "$name_line"
    echo "$desc_line"
    # `model: inherit` is deliberately dropped — Copilot has no such value, and
    # omitting `model` inherits the session model, which is the same intent.
    [ -n "$tools_csv" ] && echo "tools: $(map_tools "$tools_csv")"
    echo "---"
    echo
    echo "<!-- Generated from $CLAUDE_AGENTS/$base.md by scripts/sync-copilot-assets.sh."
    echo "     Edit that file, then run the script. Do not edit this copy. -->"
    body "$src"
  } >"$dest"
  agent_count=$((agent_count + 1))
done

if [ "$agent_count" -eq 0 ]; then
  echo "::error::no agents found under $CLAUDE_AGENTS"
  exit 1
fi

# --- Skills ----------------------------------------------------------------
# SKILL.md is the same open format on both sides (name + description
# frontmatter), so the frontmatter is copied byte for byte and only a
# provenance banner is inserted.
skill_count=0
for src in "$CLAUDE_SKILLS"/*/SKILL.md; do
  dir_name="$(basename "$(dirname "$src")")"
  mkdir -p "$OUT_SKILLS/$dir_name"
  dest="$OUT_SKILLS/$dir_name/SKILL.md"
  {
    echo "---"
    frontmatter "$src"
    echo "---"
    echo
    echo "<!-- Generated from $CLAUDE_SKILLS/$dir_name/SKILL.md by scripts/sync-copilot-assets.sh."
    echo "     Edit that file, then run the script. Do not edit this copy. -->"
    body "$src"
  } >"$dest"
  skill_count=$((skill_count + 1))

  # Supplementary resources a skill references must travel with it.
  for extra in "$(dirname "$src")"/*; do
    [ "$(basename "$extra")" = "SKILL.md" ] && continue
    cp -r "$extra" "$OUT_SKILLS/$dir_name/"
  done
done

if [ "$skill_count" -eq 0 ]; then
  echo "::error::no skills found under $CLAUDE_SKILLS"
  exit 1
fi

# --- Check mode ------------------------------------------------------------
if [ "$CHECK_ONLY" -eq 1 ]; then
  for pair in "$OUT_AGENTS|$COPILOT_AGENTS" "$OUT_SKILLS|$COPILOT_SKILLS"; do
    generated="${pair%%|*}"
    committed="${pair#*|}"
    if [ ! -d "$committed" ]; then
      echo "::error::$committed does not exist — run: bash scripts/sync-copilot-assets.sh"
      fail=1
      continue
    fi
    # --strip-trailing-cr: on a Windows checkout with core.autocrlf=true the
    # committed copies arrive as CRLF while this script writes LF. That is a
    # line-ending difference, not drift, and failing on it would train people
    # to ignore this gate.
    if ! diff -ru --strip-trailing-cr "$committed" "$generated" >/dev/null 2>&1; then
      echo "::error::$committed is out of date with its .claude/ source."
      echo "::error::Run: bash scripts/sync-copilot-assets.sh"
      diff -ru --strip-trailing-cr "$committed" "$generated" | head -40
      fail=1
    fi
  done
  [ "$fail" -eq 0 ] && \
    echo "OK: $agent_count Copilot agent(s) and $skill_count skill(s) are in sync with .claude/."
  exit "$fail"
fi

if [ "$fail" -eq 0 ]; then
  echo "Generated $agent_count agent(s) into $COPILOT_AGENTS/"
  echo "Generated $skill_count skill(s) into $COPILOT_SKILLS/"
fi
exit "$fail"
