#!/usr/bin/env bash
# Validate that every Copilot prompt file follows the standard section contract,
# so all prompts present a consistent expert-lens shape. Complements
# validate-prompt-frontmatter.sh (which checks YAML frontmatter). Run from the
# repo root.
set -uo pipefail

PROMPT_DIR=".github/prompts"
fail=0
count=0

# Each entry is "Human label|regex"; a prompt must match every regex.
# These four markers are present in every existing prompt — the contract keeps
# new prompts consistent (Goal, persona, user inputs, and a copy-paste example).
REQUIRED=(
  "Goal|^\*\*Goal:\*\*"
  "Persona (Act as)|Act as "
  "User Input section|User Input Needed"
  "Example prompt|Example Prompt to Copilot"
)

shopt -s nullglob
for f in "$PROMPT_DIR"/*.prompt.md; do
  count=$((count + 1))
  for entry in "${REQUIRED[@]}"; do
    label="${entry%%|*}"
    rx="${entry#*|}"
    if ! grep -qE "$rx" "$f"; then
      echo "::error file=$f::missing required section: $label (expected /$rx/)"
      fail=1
    fi
  done
done

if [ "$count" -eq 0 ]; then
  echo "::error::no prompt files found under $PROMPT_DIR"
  exit 1
fi

if [ "$fail" -eq 0 ]; then
  echo "OK: all $count prompt files follow the section contract."
fi
exit "$fail"
