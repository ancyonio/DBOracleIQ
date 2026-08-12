#!/usr/bin/env python3
"""Generate the prompt, skill and agent catalogue tables from the assets themselves.

The same three catalogues appeared in `README.md` and `AGENTS.md`, maintained by
hand. Every new agent meant editing both, and the first time someone forgot, a
reader would be told a capability exists that does not — or worse, would never
learn about one that does. `AGENTS.md` cannot simply drop its copies: both
runtimes load it, and `validate-skills-and-agents.sh` fails the build when an
asset is not named there.

So the tables are generated from the one place that cannot go stale — the
frontmatter each runtime actually reads. Each target file marks a region:

    <!-- catalogue:agents:start -->
    ...generated table...
    <!-- catalogue:agents:end -->

Everything outside the markers is hand-written and never touched.

    python scripts/sync_catalogues.py            # regenerate in place
    python scripts/sync_catalogues.py --check    # CI: fail if out of date

Standard library only, matching `tools/oracle_diag`, so it runs anywhere the
toolchain does. Run from the repository root.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

PROMPT_DIR = REPO / ".github" / "prompts"
SKILL_DIR = REPO / ".claude" / "skills"
AGENT_DIR = REPO / ".claude" / "agents"

TARGETS = [REPO / "README.md", REPO / "AGENTS.md"]

BANNER = (
    "*Generated from the asset frontmatter by `scripts/sync_catalogues.py` — "
    "do not edit this table by hand.*"
)


# --------------------------------------------------------------------------
# Frontmatter
# --------------------------------------------------------------------------

def frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    return match.group(1) if match else ""


def description(block: str) -> str:
    """The `description:` value, whether inline or a folded/literal block.

    Folded scalars (`>-`) span many lines, so this reads until the next
    top-level key rather than to the end of the line.
    """
    match = re.search(
        r"^description:[ \t]*(?:>-|>|\|-|\|)?[ \t]*\n?((?:.|\n)*?)(?=\n[a-zA-Z_-]+:|\Z)",
        block,
        re.MULTILINE,
    )
    if not match:
        return ""
    return " ".join(match.group(1).split())


def summarise(desc: str) -> str:
    """One line: the purpose sentence, without the routing clauses.

    Descriptions are written to route an agent, so they carry `USE FOR:` /
    `Triggers:` / `NOT FOR:` clauses that are noise in a human-facing table. The
    leading sentence is the purpose, which is exactly what a catalogue wants.
    """
    desc = desc.strip().strip('"').strip("'").strip()
    desc = re.split(r"\s+(?:USE FOR|Triggers|NOT FOR):", desc)[0]
    match = re.match(r"(.+?[.!?])(?:\s|$)", desc)
    text = (match.group(1) if match else desc).strip()
    # Escape pipes so a description can never break the table it lives in.
    return text.replace("|", r"\|")


# --------------------------------------------------------------------------
# Catalogues
# --------------------------------------------------------------------------

def prompt_rows() -> list[tuple[str, str]]:
    rows = []
    for path in sorted(PROMPT_DIR.glob("*.prompt.md")):
        name = path.name
        rows.append((f"`{name}`", summarise(description(frontmatter(path)))))
    return rows


def skill_rows() -> list[tuple[str, str]]:
    rows = []
    for path in sorted(SKILL_DIR.glob("*/SKILL.md")):
        rows.append((f"`{path.parent.name}`", summarise(description(frontmatter(path)))))
    return rows


def agent_rows() -> list[tuple[str, str]]:
    """Agents, orchestrator first — it is the entry point, not one of the pack."""
    paths = sorted(AGENT_DIR.glob("*.md"))
    paths.sort(key=lambda p: (p.stem != "oracle-review-orchestrator", p.stem))
    return [(f"`{p.stem}`", summarise(description(frontmatter(p)))) for p in paths]


CATALOGUES = {
    "prompts": ("Prompt", "Use it for", prompt_rows),
    "skills": ("Skill", "Use it for", skill_rows),
    "agents": ("Agent", "Remit", agent_rows),
}


def render(key: str) -> str:
    left, right, builder = CATALOGUES[key]
    rows = builder()
    if not rows:
        raise SystemExit(f"error: no assets found for catalogue '{key}'")
    lines = [BANNER, "", f"| {left} | {right} |", "|---|---|"]
    lines += [f"| {a} | {b} |" for a, b in rows]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Marker replacement
# --------------------------------------------------------------------------

def markers(key: str) -> tuple[str, str]:
    return f"<!-- catalogue:{key}:start -->", f"<!-- catalogue:{key}:end -->"


def apply(text: str, key: str) -> tuple[str, bool]:
    """Replace the marked region. Returns (new_text, was_present)."""
    start, end = markers(key)
    # Non-greedy across anything, including nothing at all — an empty marker
    # pair is how a new catalogue is introduced, so it has to match.
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    if not pattern.search(text):
        return text, False
    # The replacement is passed as a function: a table containing a backslash
    # sequence (an escaped pipe) would otherwise be interpreted as a regex
    # backreference and silently corrupt the output.
    return pattern.sub(lambda _: f"{start}\n{render(key)}\n{end}", text), True


def main() -> int:
    check_only = "--check" in sys.argv[1:]
    stale: list[str] = []
    touched = 0

    for target in TARGETS:
        if not target.is_file():
            print(f"::error::{target} does not exist")
            return 1

        original = target.read_text(encoding="utf-8")
        updated = original
        present = []

        for key in CATALOGUES:
            updated, found = apply(updated, key)
            if found:
                present.append(key)

        if not present:
            print(f"::error file={target.name}::no catalogue markers found. "
                  f"Add <!-- catalogue:agents:start --> / :end around a table.")
            return 1

        if updated != original:
            if check_only:
                stale.append(target.name)
            else:
                target.write_text(updated, encoding="utf-8", newline="\n")
                print(f"updated {target.name} ({', '.join(present)})")
                touched += 1
        else:
            print(f"up to date: {target.name} ({', '.join(present)})")

    if check_only:
        if stale:
            print("::error::catalogue tables are out of date in: " + ", ".join(stale))
            print("::error::Run: python scripts/sync_catalogues.py")
            return 1
        print("OK: every catalogue table matches the assets on disk.")
        return 0

    counts = {k: len(v[2]()) for k, v in CATALOGUES.items()}
    print(f"Catalogues: {counts['prompts']} prompts, {counts['skills']} skills, "
          f"{counts['agents']} agents. Files rewritten: {touched}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
