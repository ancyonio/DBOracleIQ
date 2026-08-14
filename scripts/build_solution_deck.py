#!/usr/bin/env python3
"""Generate the 16-slide OracleDBIQ solution deck as a .pptx.

The deck quotes counts that change whenever the pack does — 18 agents, 16
skills, 25 prompts, 445 tests, 24,418 lines. A hand-maintained .pptx goes stale
the first time someone adds an agent and forgets, which is the same failure the
generated catalogue tables exist to prevent. So the deck is generated too, and
`*.pptx` stays in `.gitignore`: this script is the source, the binary is a
build artefact.

    python scripts/build_solution_deck.py
    python scripts/build_solution_deck.py --out /tmp/deck.pptx

**The counts in this file are hardcoded, not introspected.** When the roster,
the test count or the line count changes, update the numbers in the slide
bodies below and re-run. The cover strip, the "measured" table on slide 12 and
the assurance stats on slide 15 are where they concentrate.

Unlike everything under `tools/`, this script is NOT standard library only: it
needs `python-pptx` (`pip install python-pptx`). That dependency is why it lives
in `scripts/` and is never imported by the toolchain or exercised in CI.

Visual identity matches the published web artifact:
  - evidence blue  #1B3A6B  (structure, headings, accents)
  - DB Time orange #B85218  (reserved exclusively for % of DB Time / metrics)
  - cool blue-biased neutrals
  - Segoe UI display + Consolas for all data and labels
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.enum.shapes import MSO_SHAPE
except ModuleNotFoundError:  # pragma: no cover - dependency guard
    sys.exit(
        "python-pptx is required to build the deck but is not installed.\n"
        "    pip install python-pptx\n"
        "It is deliberately not a dependency of tools/oracle_diag, which stays "
        "standard library only."
    )

REPO = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO / "OracleDBIQ-Solution-Deck.pptx"

# Parsed before any slide is built, so --help and a bad path fail immediately
# rather than after the whole deck has been assembled.
_parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
_parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                     help=f"output path (default: {DEFAULT_OUT.name} in the repository root)")
ARGS = _parser.parse_args()

# ---------------------------------------------------------------- palette
INK      = RGBColor(0x16, 0x1E, 0x2A)
INK_DEEP = RGBColor(0x0D, 0x13, 0x1B)
MUTED    = RGBColor(0x5C, 0x66, 0x75)
MUTED_LT = RGBColor(0x94, 0xA1, 0xB3)
ACCENT   = RGBColor(0x1B, 0x3A, 0x6B)
ACCENT_L = RGBColor(0x93, 0xB3, 0xE6)
ACC_SOFT = RGBColor(0xE4, 0xEA, 0xF4)
SIGNAL   = RGBColor(0xB8, 0x52, 0x18)
SIG_SOFT = RGBColor(0xF6, 0xE7, 0xDC)
PAPER    = RGBColor(0xFF, 0xFF, 0xFF)
SURF     = RGBColor(0xF3, 0xF5, 0xF8)
RULE     = RGBColor(0xD3, 0xD8, 0xE0)
WHITE    = RGBColor(0xFF, 0xFF, 0xFF)
OK       = RGBColor(0x25, 0x6B, 0x4E)
WARN     = RGBColor(0x8A, 0x5F, 0x0B)
CRIT     = RGBColor(0x9C, 0x31, 0x22)

DISP = "Segoe UI"
MONO = "Consolas"

W, H = 13.333, 7.5
ML, MR = 0.72, 0.72
CW = W - ML - MR

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)

_n = {"i": 0}
TOTAL = 16


# ---------------------------------------------------------------- helpers
def blank(bg=PAPER):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = bg
    return s


def rect(s, l, t, w, h, fill=None, line=None, lw=1.0):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    sh.text_frame.text = ""
    return sh


def text(s, l, t, w, h, paras, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, spec in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = spec.get("align", PP_ALIGN.LEFT)
        if spec.get("space_before"):
            p.space_before = Pt(spec["space_before"])
        p.space_after = Pt(spec.get("space_after", 0))
        if spec.get("line"):
            p.line_spacing = spec["line"]
        runs = spec["runs"] if "runs" in spec else [spec]
        for r in runs:
            run = p.add_run()
            run.text = r.get("text", "")
            f = run.font
            f.size = Pt(r.get("size", 14))
            f.bold = r.get("bold", False)
            f.name = r.get("font", DISP)
            f.color.rgb = r.get("color", INK)
            if r.get("spacing"):
                # letter-spacing via XML (python-pptx has no API for it)
                f._rPr.set("spc", str(int(r["spacing"] * 100)))
    return tb


def header(s, eyebrow, title, dark=False, title_size=30, rule_y=None):
    tcol = WHITE if dark else INK
    ecol = MUTED_LT if dark else MUTED
    acol = ACCENT_L if dark else ACCENT
    text(s, ML, 0.44, CW, 0.26, [{
        "text": eyebrow.upper(), "size": 9.5, "font": MONO,
        "color": ecol, "bold": True, "spacing": 1.6}])
    text(s, ML, 0.78, CW, 1.3, [{
        "text": title, "size": title_size, "bold": True, "color": tcol, "line": 0.98}])
    # the rule sits below the title — two-line titles need it pushed down or it
    # strikes through the second line
    if rule_y is None:
        rule_y = 1.85 if "\n" in title else 1.62
    rect(s, ML, rule_y, 1.5, 0.038, fill=acol)


def footer(s, dark=False):
    _n["i"] += 1
    col = MUTED_LT if dark else MUTED
    text(s, ML, 6.94, 5.0, 0.24,
         [{"text": "OracleDBIQ  ·  DatabaseIQ", "size": 8.5, "font": MONO, "color": col, "spacing": 0.8}])
    text(s, W - MR - 3.0, 6.94, 3.0, 0.24,
         [{"text": f"{_n['i']:02d} / {TOTAL}", "size": 8.5, "font": MONO, "color": col,
           "spacing": 0.8, "align": PP_ALIGN.RIGHT}])


def stat_cards(s, items, top, height=1.0, gap=0.11, num_size=25, bg=SURF, edge=RULE):
    n = len(items)
    cw = (CW - gap * (n - 1)) / n
    for i, (num, label) in enumerate(items):
        l = ML + i * (cw + gap)
        rect(s, l, top, cw, height, fill=bg, line=edge)
        text(s, l + 0.16, top + 0.13, cw - 0.32, 0.45,
             [{"text": num, "size": num_size, "bold": True, "color": ACCENT}])
        text(s, l + 0.16, top + 0.6, cw - 0.32, 0.34,
             [{"text": label.upper(), "size": 8, "font": MONO, "color": MUTED,
               "spacing": 1.0, "line": 1.1}])


def card(s, l, t, w, h, tag, title, body, tag_col=SIGNAL, bg=SURF):
    rect(s, l, t, w, h, fill=bg, line=RULE)
    text(s, l + 0.18, t + 0.15, w - 0.36, 0.22,
         [{"text": tag.upper(), "size": 8, "font": MONO, "color": tag_col, "spacing": 1.2, "bold": True}])
    text(s, l + 0.18, t + 0.42, w - 0.36, 0.4,
         [{"text": title, "size": 12.5, "bold": True, "color": INK, "line": 1.05}])
    text(s, l + 0.18, t + 0.9, w - 0.36, h - 1.02,
         [{"text": body, "size": 9.8, "color": MUTED, "line": 1.22}])


def table(s, headers, rows, l, t, widths, row_h=0.32, head_h=0.3,
          fs=9.5, head_fs=8, mono_cols=(), num_cols=(), col_colors=None):
    total_w = sum(widths)
    shp = s.shapes.add_table(len(rows) + 1, len(headers),
                             Inches(l), Inches(t), Inches(total_w),
                             Inches(head_h + row_h * len(rows)))
    tbl = shp.table
    tbl.first_row = False
    tbl.horz_banding = False
    for i, wd in enumerate(widths):
        tbl.columns[i].width = Inches(wd)
    tbl.rows[0].height = Inches(head_h)
    for i in range(len(rows)):
        tbl.rows[i + 1].height = Inches(row_h)

    def fill_cell(cell, txt, size, color, font, bold, align, bg):
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        cell.margin_left = Inches(0.09)
        cell.margin_right = Inches(0.09)
        cell.margin_top = Inches(0.035)
        cell.margin_bottom = Inches(0.035)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = txt
        r.font.size = Pt(size)
        r.font.name = font
        r.font.bold = bold
        r.font.color.rgb = color

    for c, htxt in enumerate(headers):
        al = PP_ALIGN.RIGHT if c in num_cols else PP_ALIGN.LEFT
        fill_cell(tbl.cell(0, c), htxt.upper(), head_fs, MUTED, MONO, True, al, PAPER)
    for r_i, row in enumerate(rows):
        bg = PAPER if r_i % 2 == 0 else SURF
        for c, val in enumerate(row):
            font = MONO if c in mono_cols else DISP
            al = PP_ALIGN.RIGHT if c in num_cols else PP_ALIGN.LEFT
            color = INK
            bold = False
            if col_colors and (r_i, c) in col_colors:
                color, bold = col_colors[(r_i, c)]
            elif c in num_cols:
                color, bold = ACCENT, True
            fill_cell(tbl.cell(r_i + 1, c), val, fs, color, font, bold, al, bg)
    return shp


def bars(s, items, l, t, w, row_h=0.46, max_pct=42.0):
    """items: (label, mono_detail, pct)"""
    lab_w = w * 0.52
    track_l = l + lab_w + 0.2
    track_w = w - lab_w - 0.2 - 0.7
    for i, (label, detail, pct) in enumerate(items):
        top = t + i * row_h
        text(s, l, top + 0.02, lab_w, 0.3,
             [{"runs": [
                 {"text": label + "  ", "size": 11, "color": INK},
                 {"text": detail, "size": 9, "font": MONO, "color": MUTED}]}])
        rect(s, track_l, top + 0.11, track_w, 0.115, fill=RULE)
        rect(s, track_l, top + 0.11, track_w * (pct / max_pct), 0.115, fill=SIGNAL)
        text(s, track_l + track_w + 0.1, top + 0.01, 0.62, 0.28,
             [{"text": f"{pct}%", "size": 11, "font": MONO, "bold": True,
               "color": SIGNAL, "align": PP_ALIGN.RIGHT}])


def callout(s, l, t, w, h, title, lines, edge=ACCENT, bg=ACC_SOFT):
    rect(s, l, t, w, h, fill=bg, line=RULE)
    rect(s, l, t, 0.05, h, fill=edge)
    text(s, l + 0.24, t + 0.14, w - 0.45, 0.24,
         [{"text": title.upper(), "size": 8.5, "font": MONO, "color": MUTED, "spacing": 1.2, "bold": True}])
    paras = []
    for i, (lead, body) in enumerate(lines):
        paras.append({"space_before": 0 if i == 0 else 5, "line": 1.18, "runs": [
            {"text": lead + " ", "size": 10.5, "bold": True, "color": INK},
            {"text": body, "size": 10.5, "color": INK}]})
    text(s, l + 0.24, t + 0.44, w - 0.45, h - 0.56, paras)


def term(s, l, t, w, h, lines, bg=SURF):
    rect(s, l, t, w, h, fill=bg, line=RULE)
    rect(s, l, t, 0.045, h, fill=SIGNAL)
    paras = [{"text": ln, "size": 9.5, "font": MONO,
              "color": INK if not ln.startswith("$") else ACCENT,
              "line": 1.32, "bold": ln.startswith("$")} for ln in lines]
    text(s, l + 0.24, t + 0.16, w - 0.42, h - 0.3, paras)


def bullets(s, l, t, w, h, items, size=11.5, gap=7, color=INK, num=False):
    paras = []
    for i, it in enumerate(items):
        marker = f"{i + 1}. " if num else "—  "
        paras.append({"space_before": 0 if i == 0 else gap, "line": 1.2, "runs": [
            {"text": marker, "size": size, "font": MONO, "color": SIGNAL},
            {"text": it, "size": size, "color": color}]})
    text(s, l, t, w, h, paras)


# ================================================================ 01 COVER
s = blank(INK_DEEP)
rect(s, 0, 0, W, 0.055, fill=SIGNAL)
rect(s, W * 0.412, 0, W * 0.588, 0.055, fill=ACCENT_L)
text(s, ML, 1.05, CW, 0.3,
     [{"text": "DATABASEIQ  ·  ORACLE PRACTICE  ·  2026", "size": 10, "font": MONO,
       "color": MUTED_LT, "spacing": 2.2, "bold": True}])
text(s, ML, 1.5, CW, 1.5,
     [{"text": "OracleDBIQ", "size": 66, "bold": True, "color": WHITE, "line": 0.95}])
text(s, ML, 2.72, CW, 0.3,
     [{"text": "log file sync = 41.2% of DB Time  —  parsed, not recalled", "size": 11,
       "font": MONO, "color": SIGNAL, "spacing": 0.6}])
text(s, ML, 3.35, 8.4, 1.4,
     [{"text": "An Oracle PL/SQL engineering pack that makes Copilot and Claude behave "
               "like a performance team — 18 specialist agents, 16 auto-routed skills, "
               "25 expert prompts, and a deterministic AWR/ASH toolchain that parses the "
               "evidence so the model never invents a number.",
       "size": 15.5, "color": RGBColor(0xDF, 0xE5, 0xEE), "line": 1.3}])
stat_cards(s, [("18", "Specialist\nagents"), ("16", "Routed\nskills"), ("25", "Expert\nprompts"),
               ("14", "Diagnostic\ncommands"), ("445", "Tests\npassing"), ("24,418", "Lines\nshipped")],
           top=5.05, height=1.12, num_size=27, bg=RGBColor(0x14, 0x1C, 0x26), edge=RGBColor(0x2A, 0x35, 0x43))
for shp in s.shapes:
    pass
text(s, ML, 6.45, CW, 0.3,
     [{"text": "Every figure counted from the repository at commit ebce4b1, branch main. "
               "Modeled figures state their assumptions.",
       "size": 9, "font": MONO, "color": MUTED_LT}])
_n["i"] += 1

# recolour cover stat text (cards were drawn with light-theme colours)
# — redraw labels/numbers on top in light-on-dark
for i, (num, label) in enumerate([("18", "SPECIALIST AGENTS"), ("16", "ROUTED SKILLS"),
                                  ("25", "EXPERT PROMPTS"), ("14", "DIAGNOSTIC COMMANDS"),
                                  ("445", "TESTS PASSING"), ("24,418", "LINES SHIPPED")]):
    gap, n = 0.11, 6
    cw = (CW - gap * (n - 1)) / n
    l = ML + i * (cw + gap)
    rect(s, l + 0.01, 5.06, cw - 0.02, 1.10, fill=RGBColor(0x14, 0x1C, 0x26))
    text(s, l + 0.16, 5.2, cw - 0.32, 0.45,
         [{"text": num, "size": 27, "bold": True, "color": ACCENT_L}])
    text(s, l + 0.16, 5.72, cw - 0.32, 0.36,
         [{"text": label, "size": 8, "font": MONO, "color": MUTED_LT, "spacing": 1.0, "line": 1.1}])

# ================================================================ 02 PROBLEM
s = blank()
header(s, "S01 · The problem", "The model is confident, the numbers are invented,\nand the change ships anyway", title_size=25)
text(s, ML, 2.02, 10.5, 0.4,
     [{"text": "Oracle tuning is an evidence discipline. A general-purpose assistant has no evidence — "
               "so it substitutes plausibility. Four failure modes recur, and all four are expensive.",
       "size": 12, "color": MUTED, "line": 1.25}])
cw4 = (CW - 0.33) / 4
for i, (tag, ttl, body) in enumerate([
    ("Failure 01", "Recalled numbers",
     "\u201cYour buffer cache hit ratio is around 92%\u201d — stated without reading a report. "
     "A wrong number that sounds right routes the whole investigation into the wrong subsystem."),
    ("Failure 02", "Ratios as evidence",
     "Buffer Hit % and Soft Parse % are the classic trap. They corroborate; they never establish. "
     "Parameter changes derived from a ratio are how outages start."),
    ("Failure 03", "Unrepresentative windows",
     "A 24-hour AWR, a window containing an instance restart, or an idle period will still "
     "produce a confident top-waits list — of noise."),
    ("Failure 04", "Context blowout",
     "A production AWR is 1–20 MB of HTML. Pasting it in is expensive, lossy, leaks schema and "
     "host names, and still invites hallucinated arithmetic."),
]):
    card(s, ML + i * (cw4 + 0.11), 2.72, cw4, 2.25, tag, ttl, body)
callout(s, ML, 5.24, CW, 1.4, "The governance gap underneath all four",
        [("", "An assistant that recommends a transaction-boundary change, a partitioning scheme "
              "or an ALTER SYSTEM with no risk class, no rollback plan, and no named human approver. "
              "That is not a productivity problem — it is an incident waiting for a change window.")],
        edge=CRIT, bg=SURF)
footer(s)

# ================================================================ 03 ARCHITECTURE
s = blank(SURF)
header(s, "S02 · Solution", "Five layers, one source of truth, two runtimes")
text(s, ML, 2.0, 10.8, 0.36,
     [{"text": "Standards live once in AGENTS.md — 3,198 lines read natively by both GitHub Copilot and Claude. "
               "Everything else is a specialist lens loaded from the path each runtime already discovers.",
       "size": 12, "color": MUTED, "line": 1.25}])
layers = [
    ("L1", "The brain — shared standards",
     "Persona, coding standards, the Evidence Doctrine and the Change Risk model. Always active.", "3,198 lines"),
    ("L2", "The specialists — agents",
     "One review domain each, with its own tool set, hand-off rules and refusal boundary.", "18 agents"),
    ("L3", "The instincts — skills",
     "Auto-matched from the request wording, so the right procedure loads without knowing its name.", "16 skills"),
    ("L4", "The lenses — prompts, chat modes, path rules",
     "Invoked when a task needs one specific expert view, a persistent persona, or file-scoped rules.", "25 + 2 + 4"),
    ("L5", "The evidence — oracle_diag toolchain",
     "Parses AWR/ASH/ADDM/plan output, validates the window, redacts, ranks, correlates to file:line.", "9,158 lines"),
]
top = 2.62
for i, (tag, ttl, body, count) in enumerate(layers):
    t0 = top + i * 0.76
    rect(s, ML, t0, CW, 0.7, fill=PAPER, line=RULE)
    text(s, ML + 0.2, t0 + 0.24, 0.5, 0.25, [{"text": tag, "size": 11, "font": MONO, "color": SIGNAL, "bold": True}])
    text(s, ML + 0.82, t0 + 0.11, 5.1, 0.28, [{"text": ttl, "size": 12.5, "bold": True, "color": INK}])
    text(s, ML + 0.82, t0 + 0.38, 8.2, 0.28, [{"text": body, "size": 10, "color": MUTED}])
    text(s, W - MR - 1.9, t0 + 0.23, 1.7, 0.28,
         [{"text": count, "size": 10.5, "font": MONO, "color": ACCENT, "align": PP_ALIGN.RIGHT, "bold": True}])
text(s, ML, 6.5, CW, 0.36,
     [{"runs": [
         {"text": "Authored once, generated for both.  ", "size": 10.5, "bold": True, "color": INK},
         {"text": "The .claude/ assets are the source; sync-copilot-assets.sh generates the 34 Copilot copies "
                  "and CI fails the build on drift. The same named agent cannot give a Copilot user different "
                  "advice from a Claude user.", "size": 10.5, "color": MUTED}]}])
footer(s)

# ================================================================ 04 AGENTS
s = blank()
header(s, "S03 · The roster", "18 specialists across the whole Oracle review surface")
groups = [
    ("Evidence · 4", "What actually happened?",
     "awr-analyst · ash-analyst · regression-analyst · diagnostics-advisor\n\n"
     "Rank by DB Time, resolve the spike AWR averaged away, separate a real regression from a busier day."),
    ("Code · 4", "What is the code doing wrong?",
     "code-analyst · sql-tuner · plsql-optimizer · bulk-processing-advisor\n\n"
     "Blast radius, single-statement plan tuning, context switching — and when bulk is the wrong answer."),
    ("Design · 4", "Is this structure justified?",
     "index-advisor · partitioning-advisor · mview-advisor · scheduler-analyst\n\n"
     "Every index justified with workload evidence; partitioning rejected when proposed on size alone."),
    ("Risk · 3", "Is this safe to ship?",
     "security-reviewer · transaction-analyst · error-handling-reviewer\n\n"
     "Injection and privilege escalation, commit placement and deadlocks, errors lost to WHEN OTHERS."),
    ("Change · 2", "How do we move it forward?",
     "legacy-modernizer · version-migration-analyst\n\n"
     "Behaviour-preserving refactoring with regression tests; 11g → 23ai readiness with plan stability."),
    ("Orchestration · 1", "Who runs the review?",
     "review-orchestrator\n\n"
     "Sequences the specialists, reconciles findings, ranks by % of DB Time, returns one verdict: "
     "APPROVE · WITH CONDITIONS · REQUEST CHANGES · BLOCK."),
]
cw3 = (CW - 0.24) / 3
for i, (tag, ttl, body) in enumerate(groups):
    col, row = i % 3, i // 3
    card(s, ML + col * (cw3 + 0.12), 2.05 + row * 2.36, cw3, 2.24, tag, ttl, body)
footer(s)

# ================================================================ 05 SKILLS + PROMPTS
s = blank(SURF)
header(s, "S04 · Library", "Routed automatically, or forced deliberately")
text(s, ML, 1.98, 11.0, 0.34,
     [{"text": "Skills carry a \u201cwhen to use\u201d description and are selected from the user\u2019s own words — "
               "nobody has to know the catalogue. Prompts are the manual override when a specific lens is wanted.",
       "size": 11.5, "color": MUTED, "line": 1.22}])
# left: skills
text(s, ML, 2.55, 5.6, 0.26,
     [{"text": "16 SKILLS — AUTO-ROUTED", "size": 9, "font": MONO, "color": MUTED, "spacing": 1.3, "bold": True}])
skills = [("oracle-awr-analysis", 1), ("oracle-ash-analysis", 1), ("oracle-awr-period-comparison", 1),
          ("oracle-change-risk-approval", 1), ("plsql-query-tuning", 0), ("plsql-bulk-processing", 0),
          ("plsql-code-optimization", 0), ("plsql-code-review", 0), ("plsql-debugging-security", 0),
          ("plsql-legacy-refactoring", 0), ("plsql-monitoring-automation", 0), ("plsql-parallelism-resources", 0),
          ("plsql-program-development", 0), ("plsql-schema-dml-design", 0), ("plsql-testing-validation", 0),
          ("plsql-version-migration", 0)]
# Uniform 2 x 8 grid — fixed cell width, so no character-width estimation and
# nothing can wrap inside a pill
PILL_W, PILL_H, PILL_GAP = 2.78, 0.325, 0.12
for i, (name, on) in enumerate(skills):
    col, row = i % 2, i // 2
    px = ML + col * (PILL_W + PILL_GAP)
    py = 2.88 + row * (PILL_H + 0.055)
    rect(s, px, py, PILL_W, PILL_H, fill=ACC_SOFT if on else PAPER, line=ACCENT if on else RULE)
    tb = text(s, px + 0.12, py + 0.085, PILL_W - 0.24, 0.2,
              [{"text": name, "size": 9, "font": MONO, "color": ACCENT if on else MUTED}])
    tb.text_frame.word_wrap = False
text(s, ML, 2.88 + 8 * (PILL_H + 0.055) + 0.16, 5.75, 0.28,
     [{"text": "Highlighted: the four evidence and governance skills.",
       "size": 9.5, "color": MUTED}])
# right: prompts
text(s, ML + 6.2, 2.55, 5.0, 0.26,
     [{"text": "25 PROMPTS — 8 DOMAINS", "size": 9, "font": MONO, "color": MUTED, "spacing": 1.3, "bold": True}])
table(s, ["Domain", "N"],
      [["Diagnostics & monitoring", "4"], ["Program development", "4"], ["SQL & data operations", "4"],
       ["Performance", "3"], ["Safety — review, security, DCL/TCL", "3"], ["Change — refactor, migrate, bulk", "3"],
       ["Structure — index, materialized views", "2"], ["Specialised — Spatial, Text", "2"]],
      ML + 6.2, 2.88, [4.45, 0.55], row_h=0.335, head_h=0.3, fs=10, num_cols=(1,))
text(s, ML, 6.5, CW, 0.34,
     [{"runs": [{"text": "CI enforces a section contract on every prompt  ", "size": 10.5, "bold": True, "color": INK},
                {"text": "— Goal, Act as, User Input Needed, Example Prompt — plus frontmatter with a mode and a "
                         "description of at least 20 characters. A malformed prompt cannot reach main.",
                 "size": 10.5, "color": MUTED}]}])
footer(s)

# ================================================================ 06 ENGINE / COMMANDS
s = blank()
header(s, "S05 · The differentiator", "The arithmetic is done by code, not by the model")
text(s, ML, 1.98, 11.2, 0.34,
     [{"text": "7,238 lines across 24 modules, standard library only — no install, no network, runs in CI and on a "
               "locked-down jump host. The model receives a small redacted findings pack; it never sees the raw report.",
       "size": 11.5, "color": MUTED, "line": 1.22}])
cmds = [
    ["analyze", "One AWR → validity verdict, workload classification, findings ranked by % of DB Time, correlated to file:line"],
    ["compare", "Baseline vs current, normalised per execution, with PLAN_HASH_VALUE change detection"],
    ["trend", "Three or more consecutive reports — is it drifting, or did it step?"],
    ["ash", "Spikes, blocking chains and plan-line attribution that AWR averaged away"],
    ["addm", "Ingests Oracle's own advisor output and cross-checks it against our ranking"],
    ["plan", "DBMS_XPLAN DISPLAY_CURSOR — runtime A-Rows vs E-Rows, not estimates"],
    ["sqlmon / hprof", "SQL Monitor reports; DBMS_HPROF hierarchical PL/SQL profiles"],
    ["scan", "Static security scan — 7 rules over dynamic SQL, privileges, credentials, swallowed exceptions"],
    ["lint", "31 version rules, 11g → 23ai — deprecated, desupported and not-yet-available features"],
    ["graph / index / sqlid", "Dependency graph and blast radius; SQL_ID computation and repository correlation"],
    ["conformance", "Validates the parser against your own AWR reports before you trust it"],
]
table(s, ["Command", "What it settles"], cmds, ML, 2.52, [2.1, CW - 2.1],
      row_h=0.352, head_h=0.3, fs=10, mono_cols=(0,))
footer(s)

# ================================================================ 07 ENGINE / PIPELINE
s = blank(SURF)
header(s, "S05 · Evidence pipeline", "Parse → refuse → redact → rank → correlate")
stages = [
    ("PARSE", "20 AWR sections recognised across HTML, text, RAC global reports and legacy Statspack. "
              "27 wait events carry a written interpretation, a code-level cause, and the next evidence that "
              "would confirm or refute it. Idle events are classified explicitly and can never enter a ranking."),
    ("REFUSE", "The validity gate returns INVALID or QUESTIONABLE for an instance restart, a snapshot gap, a "
               "zero-DB-Time or idle window, a window too long to localise an incident, or a file that is not an "
               "AWR report. On INVALID the tool exits 2 and produces no recommendations at all."),
    ("REDACT", "Database, DBID, instance, host, schema, e-mail and SQL literals are tokenised before anything "
               "leaves the environment, and the pack reports what it removed. A dedicated CI job asserts that no "
               "unredacted sensitive content reaches the model-facing output."),
    ("CORRELATE", "Each top SQL_ID is resolved to the package and line that contains it, and classified "
                  "execution-count problem, per-execution problem or mixed — which decides whether you tune "
                  "the statement or the caller."),
]
cw2 = (CW - 0.22) / 2
for i, (tag, body) in enumerate(stages):
    col, row = i % 2, i // 2
    l0, t0 = ML + col * (cw2 + 0.22), 2.15 + row * 2.2
    rect(s, l0, t0, cw2, 2.0, fill=PAPER, line=RULE)
    rect(s, l0, t0, cw2, 0.05, fill=SIGNAL if i in (1,) else ACCENT)
    text(s, l0 + 0.24, t0 + 0.24, 3.0, 0.3,
         [{"text": f"{i + 1}.  {tag}", "size": 13, "font": MONO, "bold": True,
           "color": SIGNAL if i in (1,) else ACCENT, "spacing": 1.0}])
    text(s, l0 + 0.24, t0 + 0.68, cw2 - 0.48, 1.2,
         [{"text": body, "size": 10.5, "color": MUTED, "line": 1.26}])
text(s, ML, 6.62, CW, 0.3,
     [{"text": "A raw AWR is 1–20 MB. The model-facing pack measured 19.7 KB and is bounded by finding count, "
               "not input size.", "size": 10.5, "color": INK, "bold": True}])
footer(s)

# ================================================================ 08 WORKED EXAMPLE — RANKING
s = blank()
header(s, "S06 · Proof", "From a slow hour to a line of code")
term(s, ML, 2.0, CW, 1.28, [
    "$ python -m oracle_diag analyze awrrpt_1_48120_48121.html --repo .. --format md",
    "Window Validity: VALID     Snapshots 48120 → 48121  ·  60.0 min",
    "DB Time 214.7 min  ·  AAS 3.58  ·  8 cores → CPU HEADROOM",
    "Classification: WAIT-BOUND (DB CPU = 22.0% of DB Time)",
    "Redacted: DB=1 DBID=1 EMAIL=1 HOST=1 INST=1 SCHEMA=1 SQL_LITERAL=6",
])
text(s, ML, 3.5, CW, 0.26,
     [{"text": "RANKED BY % OF DB TIME — THE ONLY CURRENCY", "size": 9, "font": MONO,
       "color": MUTED, "spacing": 1.3, "bold": True}])
bars(s, [
    ("log file sync", "5,308 s · avg 10.92 ms", 41.2),
    ("SQL_ID 3m6xnnx7z3wz5", "486,204 executions · 7 ms each", 26.8),
    ("DB CPU", "2,834 s", 22.0),
    ("db file sequential read", "avg 1.30 ms", 19.0),
    ("SQL_ID 28x8hacg9n8jw", "98.7 s/exec · 34.8M gets/exec", 9.2),
    ("buffer busy waits  ·  hard parse", "", 6.6),
], ML, 3.85, CW)
text(s, ML, 6.68, CW, 0.3,
     [{"text": "A ranking, not a partition — wait time and SQL time overlap by construction. "
               "SQL*Net message from client was excluded as idle.",
       "size": 9.5, "color": MUTED}])
footer(s)

# ================================================================ 09 WORKED EXAMPLE — FINDING
s = blank(SURF)
header(s, "S06 · Proof", "Finding 2, exactly as delivered")
callout(s, ML, 2.05, CW, 2.55, "Commit latency dominates DB Time", [
    ("Evidence ·", "user commits = 486,190 (Instance Activity Statistics); log file sync = 41.2% of DB Time, "
                   "average wait 10.92 ms."),
    ("Correlation ·", "pkg_billing.pkb:19 — PKG_BILLING.APPLY_CHARGES, COMMIT inside a cursor loop."),
    ("Recommendation ·", "Replace with BULK COLLECT … LIMIT + FORALL … SAVE EXCEPTIONS and one commit per batch; "
                         "size LIMIT to bound PGA."),
    ("Impact HIGH  ·  Risk MEDIUM  ·  Confidence MEDIUM (OBSERVED) —", "transaction boundary change; "
                                                                       "restart and recovery semantics change."),
    ("Validation ·", "Re-run the same window; compare DB Time, log file sync %, user commits and elapsed "
                     "per execution against this baseline."),
], edge=ACCENT, bg=PAPER)
callout(s, ML, 4.82, CW, 1.85, "Every report ends here — \u201cNot Determinable From This AWR\u201d", [
    ("", "SQL ordered by CPU Time, User I/O Wait Time and Reads were not present in this report  ·  "
         "plan-level row-source statistics are not in an AWR at all — capture DISPLAY_CURSOR  ·  sub-window "
         "spikes and blocking chains are averaged away — use ASH  ·  3 top statements could not be located "
         "in this repository."),
    ("", "Naming the limits of the evidence is a required output section, not a caveat the model may skip."),
], edge=CRIT, bg=PAPER)
footer(s)

# ================================================================ 10 GOVERNANCE — RISK
s = blank()
header(s, "S07 · Control", "Nothing destructive is executed.\nHigh risk needs a named human.", title_size=26)
table(s, ["Class", "Covers", "Approval required"], [
    ["LOW", "Formatting, naming, comments, non-functional refactoring", "Reviewer"],
    ["MEDIUM", "SQL rewrite, PL/SQL optimisation, bulk and collection changes, index recommendation, "
               "statistics strategy", "Developer + reviewer, tested at production-like volume"],
    ["HIGH", "Transaction boundaries, triggers, privileges and AUTHID, partitioning, materialized views, "
             "dynamic SQL, production DDL, data migration, ALTER SYSTEM (including anything derived from an "
             "AWR advisory), SQL plan baselines and profiles",
     "Named DBA approval, change window, rollback plan — mandatory"],
], ML, 2.15, [1.25, 6.6, 4.04], row_h=0.95, head_h=0.32, fs=10.5, mono_cols=(0,),
    col_colors={(0, 0): (OK, True), (1, 0): (WARN, True), (2, 0): (CRIT, True),
                (2, 2): (CRIT, True)})
text(s, ML, 5.55, 5.9, 0.28,
     [{"text": "THE 12-FIELD CHANGE RECORD", "size": 9, "font": MONO, "color": MUTED, "spacing": 1.3, "bold": True}])
text(s, ML, 5.87, 5.9, 0.9,
     [{"text": "Original code · problem with evidence · root cause · recommended change · optimised code · "
               "functional impact · performance impact and the metric that shows it · security impact · "
               "compatibility impact · testing required · rollback considerations · risk class and approvers.",
       "size": 10, "color": MUTED, "line": 1.22}])
text(s, ML + 6.35, 5.55, 5.3, 0.28,
     [{"text": "HUMAN-IN-THE-LOOP CHAIN", "size": 9, "font": MONO, "color": MUTED, "spacing": 1.3, "bold": True}])
text(s, ML + 6.35, 5.87, 5.3, 0.9,
     [{"text": "AI recommendation → developer review → DBA review → security review → named approval → "
               "change window → post-change validation → rollback if validation fails.",
       "size": 10, "font": MONO, "color": ACCENT, "line": 1.28}])
footer(s)

# ================================================================ 11 GOVERNANCE — RULES
s = blank(SURF)
header(s, "S07 · Control", "Eight non-negotiable rules")
rect(s, ML, 2.05, CW, 4.5, fill=PAPER, line=RULE)
bullets(s, ML + 0.4, 2.35, CW - 0.8, 4.0, [
    "Analyze → Explain → Recommend → Generate → Validate → Test → Review → Approve. Never analyze → modify production.",
    "The AI emits DDL/DML for review; it never runs it. No urgency or confidence level removes the approval requirement.",
    "No change without a stated rollback. If the undo cannot be described, the change is not ready.",
    "Business behaviour is preserved unless changing it was the explicit ask. A faster result with different semantics is a defect.",
    "Every optimisation needs functional (utPLSQL) and performance regression validation, normalised per execution.",
    "Every performance claim needs a measurement — no improvement percentage without one.",
    "No parameter change derived from a ratio, and never an undocumented underscore parameter.",
    "Security outranks performance. A Critical finding blocks the change set regardless of its speed benefit.",
], size=12.5, gap=13, num=True)
footer(s)

# ================================================================ 12 MEASURED
s = blank()
header(s, "S08 · Quantitative — measured", "What is actually in the box")
left = [
    ["Specialist agents", "18", "1 orchestrator + 17 domain specialists"],
    ["Auto-routed skills", "16", "4 evidence/governance + 12 development"],
    ["Expert prompts", "25", "Across 8 domains, CI-validated contract"],
    ["Chat modes", "2", "dba-diagnostics (read-only), plsql-tuning"],
    ["Path-scoped rule files", "4", "PL/SQL, packages, tests, migrations"],
    ["Diagnostic CLI commands", "14", "AWR, ASH, ADDM, plan, scan, lint, graph"],
    ["AWR sections parsed", "20", "HTML + text + RAC + legacy Statspack"],
    ["Wait events interpreted", "27", "With cause, next evidence, idle flag"],
    ["Version-compat. rules", "31", "11g · 12c · 18c · 19c · 21c · 23ai"],
]
right = [
    ["Security scan rules", "7", "Dynamic SQL, privileges, credentials"],
    ["Finding generators", "8", "Wait, SQL, commit, parse, segment, RAC…"],
    ["Redaction classes", "7", "DB · DBID · instance · host · schema · e-mail · literal"],
    ["Automated tests", "445", "183 functions parametrised · 1.83 s"],
    ["Report fixtures", "15", "Including 5 negative cases"],
    ["CI workflows", "4", "Lint · docs · Oracle 23ai Free · toolchain"],
    ["Runnable diagnostic SQL", "5", "Window picker, ASH, blocking, SPM"],
    ["utPLSQL reference tests", "14", "Characterisation, equivalence, boundary"],
    ["Total lines shipped", "24,418", "9,158 Py · 11,411 MD · 1,384 SQL"],
]
table(s, ["Dimension", "N", "Detail"], left, ML, 2.05, [2.35, 0.62, 2.93],
      row_h=0.48, head_h=0.3, fs=9.5, num_cols=(1,))
table(s, ["Dimension", "N", "Detail"], right, ML + 6.2, 2.05, [2.35, 0.68, 2.87],
      row_h=0.48, head_h=0.3, fs=9.5, num_cols=(1,))
footer(s)

# ================================================================ 13 MODELED
s = blank(SURF)
header(s, "S09 · Quantitative — modeled", "Where the economics come from")
text(s, ML, 1.98, 11.4, 0.34,
     [{"text": "The pack\u2019s own doctrine forbids an improvement percentage without a measurement — so these are "
               "labelled models, not results. Each states its assumption and the measurement that would confirm it.",
       "size": 11.5, "color": MUTED, "line": 1.22}])
table(s, ["Effect", "Model", "Assumption & how to confirm"], [
    ["Context cost per AWR analysis", "~99% less",
     "AWR is 1–20 MB; the pack measured 19.7 KB (~5k tokens) and is bounded by finding count, not input size. "
     "Confirm by measuring your own report against the pack."],
    ["Arithmetic hallucination surface", "0",
     "Structural, not modeled: every metric is parsed, and the raw report never enters context. "
     "Confirm by diffing any figure against the source report."],
    ["Triage on a production slowdown", "hours → minutes",
     "Assumes today's path is generate → read manually → correlate SQL_ID by hand. Confirm by timing both paths "
     "on the same incident."],
    ["Dual-runtime maintenance", "34 → 0 files",
     "Measured: the .github/ copies are generated and CI fails on drift. Confirm with sync-copilot-assets.sh --check."],
    ["Wrong-window investigations", "gated at exit 2",
     "Measured: 5 negative fixtures assert idle, restarted, truncated and non-AWR inputs are refused. "
     "Confirm by analysing a 24-hour report."],
    ["Review coverage per change", "7 lenses",
     "Evidence → code → security → transactions → error handling → version → risk, versus one generalist pass."],
    ["Sensitive data leaving the estate", "0 classes",
     "Measured: 7 redaction classes, asserted by a dedicated CI job and 9 redaction tests."],
], ML, 2.5, [2.85, 1.42, CW - 4.27], row_h=0.575, head_h=0.32, fs=9.8, num_cols=(1,))
footer(s)

# ================================================================ 14 QUALITATIVE
s = blank()
header(s, "S10 · Qualitative", "What changes about how the team works")
quals = [
    ("Trust", "Findings you can defend in a change board",
     "Every finding names its AWR section, its % of DB Time, the file:line it maps to, its risk and confidence, "
     "and the measurement that would prove the fix. A reviewable artefact, not a chat transcript."),
    ("Consistency", "One standard, every developer, both tools",
     "A Copilot user and a Claude user get the same agent, skill and verdict. Seniority no longer determines "
     "whether a review catches a bare WHEN OTHERS."),
    ("Safety", "Risk is assigned before anyone argues about it",
     "The class is attached at recommendation time — a transaction-boundary change arrives already marked HIGH "
     "with a rollback plan and a named-approver requirement."),
    ("Honesty", "\u201cNot determinable\u201d is a required section",
     "The most valuable output of a diagnostic tool is often the boundary of what it can see. Making that "
     "mandatory stops silent extrapolation becoming a production change."),
    ("Sovereignty", "Nothing leaves that shouldn\u2019t",
     "Standard-library Python, no network, no install. Reports are parsed and redacted locally; only the findings "
     "pack is ever seen by a model. Runs air-gapped, unchanged."),
    ("Focus", "Tune the caller, not the statement",
     "Classifying each top SQL as an execution-count or per-execution problem redirects effort that would go into "
     "optimising a 7-millisecond statement that simply ran half a million times."),
]
for i, (tag, ttl, body) in enumerate(quals):
    col, row = i % 3, i // 3
    card(s, ML + col * (cw3 + 0.12), 2.05 + row * 2.36, cw3, 2.24, tag, ttl, body, tag_col=ACCENT)
footer(s)

# ================================================================ 15 ASSURANCE
s = blank(SURF)
header(s, "S11 · Engineering assurance", "Tested like a product, not authored like a document")
stat_cards(s, [("445", "Tests passing"), ("1.83s", "Suite runtime"), ("15", "Report fixtures"),
               ("5", "Negative fixtures"), ("4", "CI workflows"), ("2", "Python versions")],
           top=2.02, height=0.95, num_size=23, bg=PAPER)
table(s, ["Test suite", "Fns", "What it holds in place"], [
    ["test_diagnostics_extensions", "33", "ASH, ADDM, plan, SQL Monitor and HPROF parsers"],
    ["test_static_analysis", "24", "Security scan rules and version lint across releases"],
    ["test_analysis_rules", "22", "Ranking, idle exclusion, workload classification, findings"],
    ["test_awr_parser", "21", "Section recognition: HTML, text, RAC, Statspack"],
    ["test_agent_contracts", "20", "Every agent's frontmatter, remit and tool set stays valid"],
    ["test_copilot_wiring", "19", "Generated Copilot assets match the .claude/ source exactly"],
    ["test_report_contract", "16", "Required sections — including \u201cNot Determinable\u201d — always present"],
    ["test_correlation", "12", "SQL_ID computation and repository file:line matching"],
    ["test_redaction", "9", "No unredacted sensitive content reaches the model-facing pack"],
    ["test_validity_gate", "7", "Unrepresentative windows are refused, not analysed"],
], ML, 3.18, [3.4, 0.68, CW - 4.08], row_h=0.3, head_h=0.28, fs=9.5, mono_cols=(0,), num_cols=(1,))
text(s, ML, 6.55, CW, 0.3,
     [{"runs": [{"text": "Beyond static checks:  ", "size": 10.5, "bold": True, "color": INK},
                {"text": "the Oracle workflow compiles against a real Oracle 23ai Free container "
                         "and runs the utPLSQL suites.", "size": 10.5, "color": MUTED}]}])
footer(s)

# ================================================================ 16 ADOPTION
s = blank(INK_DEEP)
rect(s, 0, 0, W, 0.055, fill=SIGNAL)
rect(s, W * 0.412, 0, W * 0.588, 0.055, fill=ACCENT_L)
text(s, ML, 0.75, CW, 0.26,
     [{"text": "S12 · ADOPTION", "size": 9.5, "font": MONO, "color": MUTED_LT, "spacing": 1.8, "bold": True}])
text(s, ML, 1.12, 10.5, 0.9,
     [{"text": "Clone it, open it, and the standards are already on", "size": 30, "bold": True,
       "color": WHITE, "line": 1.0}])
rect(s, ML, 2.02, 1.5, 0.038, fill=ACCENT_L)
cw2b = (CW - 0.5) / 2
for i, (ttl, items) in enumerate([
    ("Day one", [
        "Open the repo in an editor with Copilot and/or Claude — AGENTS.md applies to every interaction automatically.",
        "Point oracle_diag at a real AWR and run conformance to validate the parser against your own output.",
        "No install, no dependencies, no network: standard-library Python 3.9+.",
    ]),
    ("Making it yours", [
        "Team conventions change → edit AGENTS.md. Behaviour updates for both tools everywhere.",
        "New agent or skill → author under .claude/, run the sync scripts; CI enforces the rest.",
        "New wait events or AWR sections → extend waits.py and add a fixture assertion. CI rejects it without one.",
    ]),
]):
    l0 = ML + i * (cw2b + 0.5)
    text(s, l0, 2.45, cw2b, 0.28,
         [{"text": ttl.upper(), "size": 9.5, "font": MONO, "color": SIGNAL, "spacing": 1.4, "bold": True}])
    paras = []
    for j, it in enumerate(items):
        paras.append({"space_before": 0 if j == 0 else 11, "line": 1.24, "runs": [
            {"text": "—  ", "size": 12, "font": MONO, "color": ACCENT_L},
            {"text": it, "size": 12, "color": RGBColor(0xDF, 0xE5, 0xEE)}]})
    text(s, l0, 2.85, cw2b, 1.9, paras)
rect(s, ML, 5.05, CW, 1.5, fill=RGBColor(0x14, 0x1C, 0x26), line=RGBColor(0x2A, 0x35, 0x43))
rect(s, ML, 5.05, 0.05, 1.5, fill=SIGNAL)
text(s, ML + 0.32, 5.28, CW - 0.7, 0.26,
     [{"text": "THE THESIS IN ONE LINE", "size": 9, "font": MONO, "color": MUTED_LT, "spacing": 1.4, "bold": True}])
text(s, ML + 0.32, 5.62, CW - 0.7, 0.8,
     [{"text": "Two things make Oracle performance advice trustworthy: the numbers have to be parsed rather than "
               "recalled, and the change has to be classified rather than assumed safe. OracleDBIQ builds both "
               "into the tool — so neither depends on who is at the keyboard.",
       "size": 14, "color": WHITE, "line": 1.26}])
footer(s, dark=True)

ARGS.out.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(ARGS.out))
print(f"saved:  {ARGS.out}")
print(f"slides: {len(prs.slides._sldIdLst)}")
