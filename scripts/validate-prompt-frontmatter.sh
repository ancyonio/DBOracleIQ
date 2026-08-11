#!/usr/bin/env bash
# Validate that every Copilot prompt file carries usable YAML frontmatter.
# Fails (exit 1) if any prompt is missing frontmatter, a `mode`, or a
# non-empty `description`. Run from the repo root.
set -uo pipefail

PROMPT_DIR=".github/prompts"
fail=0
count=0

shopt -s nullglob
for f in "$PROMPT_DIR"/*.prompt.md; do
  count=$((count + 1))
  # First line must open a YAML frontmatter block.
  if [ "$(head -1 "$f")" != "---" ]; then
    echo "::error file=$f::missing YAML frontmatter (file must start with '---')"
    fail=1
    continue
  fi
  # Extract the frontmatter block (between the first two '---' lines).
  fm="$(awk 'NR==1{next} /^---[[:space:]]*$/{exit} {print}' "$f")"
  if ! grep -Eq '^mode:[[:space:]]*\S+' <<<"$fm"; then
    echo "::error file=$f::frontmatter missing a non-empty 'mode:' key"
    fail=1
  fi
  desc="$(grep -E '^description:[[:space:]]*' <<<"$fm" | sed -E 's/^description:[[:space:]]*//')"
  # Strip surrounding quotes/whitespace to test for real content.
  desc_trim="$(sed -E 's/^["'\'' ]+|["'\'' ]+$//g' <<<"$desc")"
  if [ -z "$desc_trim" ]; then
    echo "::error file=$f::frontmatter missing a non-empty 'description:' key"
    fail=1
  elif [ "${#desc_trim}" -lt 20 ]; then
    echo "::error file=$f::'description' is too short (<20 chars) to be useful for routing"
    fail=1
  fi
done

if [ "$count" -eq 0 ]; then
  echo "::error::no prompt files found under $PROMPT_DIR"
  exit 1
fi

if [ "$fail" -eq 0 ]; then
  echo "OK: all $count prompt files have valid frontmatter."
fi
exit "$fail"
