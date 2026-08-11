#!/usr/bin/env bash
# Validate the skill and agent catalogues the same way prompts are validated,
# on BOTH runtimes: the .claude/ sources and the generated GitHub Copilot
# catalogues under .github/.
#
# Previously only .github/prompts/ had a CI contract, so a malformed skill or
# agent failed silently: the file sat in the repository looking authoritative
# and was never loaded. Run from the repo root.
set -uo pipefail

SKILL_DIR=".claude/skills"
AGENT_DIR=".claude/agents"
COPILOT_SKILL_DIR=".github/skills"
COPILOT_AGENT_DIR=".github/agents"
MIN_DESC=40

fail=0
shopt -s nullglob

frontmatter() {
  awk 'NR==1{next} /^---[[:space:]]*$/{exit} {print}' "$1"
}

# --- Skills ----------------------------------------------------------------
skills=("$SKILL_DIR"/*/SKILL.md)
if [ "${#skills[@]}" -eq 0 ]; then
  echo "::error::no skills found under $SKILL_DIR"
  exit 1
fi

for f in "${skills[@]}"; do
  dir_name="$(basename "$(dirname "$f")")"

  if [ "$(head -1 "$f")" != "---" ]; then
    echo "::error file=$f::missing YAML frontmatter (file must start with '---')"
    fail=1
    continue
  fi
  fm="$(frontmatter "$f")"

  name="$(grep -E '^name:' <<<"$fm" | sed -E 's/^name:[[:space:]]*//' | tr -d '"'"'"' ')"
  if [ -z "$name" ]; then
    echo "::error file=$f::frontmatter missing a 'name:' key"
    fail=1
  elif [ "$name" != "$dir_name" ]; then
    echo "::error file=$f::name '$name' does not match its directory '$dir_name' (routing will break)"
    fail=1
  fi

  # The description is what decides whether the skill is ever selected, so an
  # empty or terse one makes the skill dead weight.
  desc="$(sed -n '/^description:/,/^[a-z_]*:/p' <<<"$fm" | sed '$d' | tr '\n' ' ')"
  desc_len="${#desc}"
  if [ "$desc_len" -lt "$MIN_DESC" ]; then
    echo "::error file=$f::'description' is too short ($desc_len chars) to route on"
    fail=1
  fi
  if ! grep -qiE 'USE FOR|Triggers:' <<<"$desc"; then
    echo "::error file=$f::description must state when to use the skill (a 'USE FOR:' or 'Triggers:' clause)"
    fail=1
  fi

  # A skill nobody can find is a skill nobody uses.
  if ! grep -q "$dir_name" AGENTS.md; then
    echo "::error file=$f::'$dir_name' is not referenced in AGENTS.md, the single source of truth"
    fail=1
  fi
done

# --- Agents ----------------------------------------------------------------
agents=("$AGENT_DIR"/*.md)
if [ "${#agents[@]}" -eq 0 ]; then
  echo "::error::no agents found under $AGENT_DIR"
  exit 1
fi

for f in "${agents[@]}"; do
  base="$(basename "$f" .md)"
  if [ "$(head -1 "$f")" != "---" ]; then
    echo "::error file=$f::missing YAML frontmatter"
    fail=1
    continue
  fi
  fm="$(frontmatter "$f")"

  for key in name description tools; do
    if ! grep -qE "^${key}:[[:space:]]*\S" <<<"$fm"; then
      echo "::error file=$f::frontmatter missing a non-empty '${key}:' key"
      fail=1
    fi
  done

  name="$(grep -E '^name:' <<<"$fm" | sed -E 's/^name:[[:space:]]*//' | tr -d '"'"'"' ')"
  if [ -n "$name" ] && [ "$name" != "$base" ]; then
    echo "::error file=$f::name '$name' does not match filename '$base'"
    fail=1
  fi

  if ! grep -q "$base" AGENTS.md; then
    echo "::error file=$f::'$base' is not referenced in AGENTS.md"
    fail=1
  fi
done

# --- Generated GitHub Copilot catalogue ------------------------------------
# The .claude/ files above are the authored sources; Copilot loads the copies
# below. A source that never reached .github/ is a capability Copilot users do
# not have, however good the source looks.
copilot_agents=("$COPILOT_AGENT_DIR"/*.agent.md)
if [ "${#copilot_agents[@]}" -eq 0 ]; then
  echo "::error::no Copilot agents under $COPILOT_AGENT_DIR — run: bash scripts/sync-copilot-assets.sh"
  fail=1
elif [ "${#copilot_agents[@]}" -ne "${#agents[@]}" ]; then
  echo "::error::${#agents[@]} Claude agent(s) but ${#copilot_agents[@]} Copilot agent(s) — the catalogues have diverged"
  fail=1
fi

for f in "${copilot_agents[@]}"; do
  base="$(basename "$f" .agent.md)"
  if [ ! -f "$AGENT_DIR/$base.md" ]; then
    echo "::error file=$f::no .claude source — a generated agent must have one"
    fail=1
    continue
  fi
  if [ "$(head -1 "$f")" != "---" ]; then
    echo "::error file=$f::missing YAML frontmatter"
    fail=1
    continue
  fi
  fm="$(frontmatter "$f")"

  # GitHub requires `description`; `name` is optional but we always emit it,
  # and it must match the filename or the override hierarchy picks the wrong one.
  if ! grep -qE '^description:[[:space:]]*\S' <<<"$fm"; then
    echo "::error file=$f::frontmatter missing a non-empty 'description:' key"
    fail=1
  fi
  name="$(grep -E '^name:' <<<"$fm" | sed -E 's/^name:[[:space:]]*//' | tr -d '"'"'"' ')"
  if [ -n "$name" ] && [ "$name" != "$base" ]; then
    echo "::error file=$f::name '$name' does not match filename '$base'"
    fail=1
  fi

  # Claude tool names would be silently ignored by Copilot, leaving an agent
  # that looks tool-equipped and is not.
  tools_line="$(grep -E '^tools:' <<<"$fm")"
  if [ -n "$tools_line" ] && grep -qE "'(Read|Grep|Glob|Bash|Edit|Write|Agent)'" <<<"$tools_line"; then
    echo "::error file=$f::untranslated Claude tool name in '$tools_line'"
    fail=1
  fi

  # Copilot caps the prompt body at 30,000 characters.
  body_chars="$(awk 'NR==1{next} !seen && /^---[[:space:]]*$/{seen=1;next} seen' "$f" | wc -c | tr -d ' ')"
  if [ "$body_chars" -gt 30000 ]; then
    echo "::error file=$f::body is $body_chars chars; GitHub Copilot's limit is 30000"
    fail=1
  fi
done

copilot_skills=("$COPILOT_SKILL_DIR"/*/SKILL.md)
if [ "${#copilot_skills[@]}" -eq 0 ]; then
  echo "::error::no Copilot skills under $COPILOT_SKILL_DIR — run: bash scripts/sync-copilot-assets.sh"
  fail=1
elif [ "${#copilot_skills[@]}" -ne "${#skills[@]}" ]; then
  echo "::error::${#skills[@]} Claude skill(s) but ${#copilot_skills[@]} Copilot skill(s) — the catalogues have diverged"
  fail=1
fi

for f in "${copilot_skills[@]}"; do
  dir_name="$(basename "$(dirname "$f")")"
  if [ ! -f "$SKILL_DIR/$dir_name/SKILL.md" ]; then
    echo "::error file=$f::no .claude source — a generated skill must have one"
    fail=1
    continue
  fi
  fm="$(frontmatter "$f")"
  name="$(grep -E '^name:' <<<"$fm" | sed -E 's/^name:[[:space:]]*//' | tr -d '"'"'"' ')"
  if [ "$name" != "$dir_name" ]; then
    echo "::error file=$f::name '$name' does not match its directory '$dir_name' (routing will break)"
    fail=1
  fi
done

if [ "$fail" -eq 0 ]; then
  echo "OK: ${#skills[@]} skill(s) and ${#agents[@]} agent(s) valid and referenced from AGENTS.md."
  echo "OK: ${#copilot_skills[@]} Copilot skill(s) and ${#copilot_agents[@]} Copilot agent(s) generated and well-formed."
fi
exit "$fail"
