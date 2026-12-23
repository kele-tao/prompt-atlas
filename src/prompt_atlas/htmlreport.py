"""Self-contained HTML report: inline CSS, inline SVG, no JavaScript, no CDN.

The report is a single file so it can be attached to a PR or opened offline.
Interactivity is native HTML - `<details>` panels, in-page anchors and CSS
hover states - so it works with scripting disabled and leaks nothing.

Every value printed comes from a real lint run; the rule reference at the
bottom is the same catalogue `prompt-atlas rules` prints.
"""

from __future__ import annotations

import html as html_mod
import math
from collections import Counter
from collections.abc import Iterable, Sequence

from .catalog import RULE_DOCS
from .model import AXES, SEVERITY_RANK, LintResult
from .reporters import summary_labels, summary_row
from .rules import RULE_NAMES
from .scorer import letter_grade

GRADE_COLORS = {
    "A+": "#16a34a",
    "A": "#16a34a",
    "A-": "#22c55e",
    "B+": "#84cc16",
    "B": "#eab308",
    "B-": "#f59e0b",
    "C+": "#f97316",
    "C": "#ef4444",
    "D+": "#dc2626",
    "D": "#b91c1c",
    "F": "#991b1b",
}
SEVERITY_COLORS = {"error": "#ef4444", "warning": "#f59e0b", "info": "#64748b"}
#: (lower bound, exclusive upper bound, axis label) for the score histogram.
HIST_BUCKETS: tuple[tuple[float, float, str], ...] = (
    (0.0, 60.0, "0-59"),
    (60.0, 70.0, "60s"),
    (70.0, 80.0, "70s"),
    (80.0, 90.0, "80s"),
    (90.0, 100.01, "90+"),
)

CSS = """
:root {
  --bg: #070b12;
  --panel: #0f1626;
  --panel-2: #0b1220;
  --line: #1e293b;
  --text: #e6edf7;
  --muted: #8797af;
  --accent: #22d3ee;
  --radius: 14px;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; padding: 0 28px 72px;
  background:
    radial-gradient(1100px 520px at 12% -8%, #14243c 0%, transparent 62%),
    radial-gradient(900px 480px at 92% 0%, #0e2a33 0%, transparent 58%),
    var(--bg);
  color: var(--text);
  font: 15px/1.6 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.wrap { max-width: 1160px; margin: 0 auto; }
.top {
  position: sticky; top: 0; z-index: 5;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding: 14px 0; margin-bottom: 18px;
  background: linear-gradient(180deg, rgba(7,11,18,.94) 70%, rgba(7,11,18,0));
  border-bottom: 1px solid rgba(30,41,59,.7);
}
.brand { display: flex; align-items: center; gap: 10px; font-weight: 700; letter-spacing: -0.01em; }
.brand .mark {
  width: 22px; height: 22px; border-radius: 7px;
  background: conic-gradient(from 210deg, #22d3ee, #6366f1, #22d3ee);
  box-shadow: 0 0 18px rgba(34,211,238,.35);
}
.brand .ver {
  font: 600 11px/1 ui-monospace, Consolas, monospace; color: var(--accent);
  border: 1px solid rgba(34,211,238,.35); border-radius: 999px; padding: 3px 8px;
}
nav { display: flex; gap: 18px; }
nav a { color: var(--muted); text-decoration: none; font-size: 13.5px; font-weight: 600; }
nav a:hover { color: var(--accent); }
h1 { font-size: 30px; margin: 8px 0 4px; letter-spacing: -0.025em; }
.sub { color: var(--muted); margin: 0 0 22px; max-width: 78ch; }
.grid { display: grid; gap: 16px; }
.overview { grid-template-columns: 1.15fr 1fr 1fr 1fr; align-items: stretch; }
.two { grid-template-columns: 1fr 1fr; }
.card {
  background: linear-gradient(180deg, var(--panel) 0%, var(--panel-2) 100%);
  border: 1px solid var(--line); border-radius: var(--radius); padding: 18px 20px;
}
.card h2 {
  font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.09em;
  color: var(--muted); margin: 0 0 12px; font-weight: 700;
}
.tile .value { font-size: 26px; font-weight: 700; line-height: 1.15; letter-spacing: -0.02em; }
.tile .value.small { font-size: 19px; word-break: break-word; }
.tile .note { color: var(--muted); font-size: 13px; margin-top: 6px; }
.ring-card { display: flex; align-items: center; gap: 18px; }
.ring-card .side { min-width: 0; }
.ring-card .mean-label { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .09em; }
.ring-card .mean-note { color: var(--muted); font-size: 13px; margin-top: 4px; }
.ring { flex: 0 0 auto; }
.ring-value { font-size: 30px; font-weight: 700; fill: var(--text); }
.ring-grade { font-size: 13px; font-weight: 700; fill: var(--muted); }
svg text { font-family: ui-sans-serif, system-ui, "Segoe UI", sans-serif; }
.hist-label { font-size: 11px; fill: var(--muted); }
.hist-count { font-size: 11px; font-weight: 700; fill: var(--text); }
table { width: 100%; border-collapse: collapse; margin-top: 4px; }
th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line);
  font-size: 14px; vertical-align: top; }
th { color: var(--muted); font-weight: 700; font-size: 11px; text-transform: uppercase;
  letter-spacing: 0.07em; }
tr:last-child td { border-bottom: none; }
tbody tr:hover td { background: rgba(34,211,238,.045); }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.mono { font-family: ui-monospace, SFMono-Regular, Consolas, "Cascadia Mono", monospace; }
.meter { display: inline-block; width: 76px; height: 6px; border-radius: 99px;
  background: #1b2334; overflow: hidden; vertical-align: middle; margin-left: 8px; }
.meter span { display: block; height: 100%; border-radius: 99px; }
.bar { display: flex; align-items: center; gap: 10px; margin: 7px 0; }
.bar span.name { width: 92px; color: var(--muted); font-size: 12.5px; }
.bar .track { flex: 1; height: 9px; background: #1b2334; border-radius: 99px; overflow: hidden; }
.bar .fill { display: block; height: 100%; border-radius: 99px; }
.bar b { width: 44px; text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; }
.pill { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 11px;
  font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; white-space: nowrap; }
.rule { color: var(--accent); font-family: ui-monospace, Consolas, monospace; font-size: 12.5px; }
.hint { color: var(--muted); font-size: 13px; }
.section { margin-top: 26px; }
.section > h3 { font-size: 15px; margin: 0 0 12px; letter-spacing: -0.01em; }
.rb { display: flex; align-items: center; gap: 10px; margin: 8px 0; }
.rb .code { width: 46px; color: var(--accent); font-family: ui-monospace, Consolas, monospace;
  font-size: 12.5px; }
.rb .rname { width: 168px; color: var(--muted); font-size: 12.5px; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.rb .track { flex: 1; height: 9px; background: #1b2334; border-radius: 99px; overflow: hidden; }
.rb .fill { display: block; height: 100%; border-radius: 99px; }
.rb .count { width: 30px; text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; }
.empty { color: var(--muted); margin: 4px 0 0; }
.panel {
  border: 1px solid var(--line); border-radius: 12px; margin: 10px 0;
  background: linear-gradient(180deg, var(--panel) 0%, var(--panel-2) 100%);
}
.panel[open] { border-color: #26364d; }
.panel:target { border-color: rgba(34,211,238,.65); box-shadow: 0 0 0 3px rgba(34,211,238,.12); }
.panel summary {
  display: flex; align-items: center; gap: 12px; cursor: pointer;
  padding: 12px 16px; list-style: none; border-radius: 12px;
}
.panel summary::-webkit-details-marker { display: none; }
.panel summary:hover { background: rgba(34,211,238,.05); }
.panel .caret { color: var(--muted); font-size: 12px; transition: transform .15s ease; }
.panel[open] .caret { transform: rotate(90deg); }
.panel .pname { font-weight: 600; }
.panel .pscore { margin-left: auto; font-weight: 700; font-variant-numeric: tabular-nums; }
.panel .pmeta { color: var(--muted); font-size: 12.5px; }
.panel-body { padding: 4px 16px 16px; border-top: 1px solid var(--line); }
.finding { display: flex; gap: 10px; padding: 7px 0; border-bottom: 1px dashed rgba(30,41,59,.9); }
.finding:last-child { border-bottom: none; }
.finding .fmsg { flex: 1; }
.finding .fhin { color: var(--muted); font-size: 13px; margin-top: 2px; }
.finding .floc { color: var(--muted); font-size: 12px; font-family: ui-monospace, Consolas, monospace; }
.ref td { font-size: 13px; }
footer { color: var(--muted); font-size: 12.5px; margin-top: 36px;
  border-top: 1px solid var(--line); padding-top: 16px; }
@media (max-width: 900px) {
  .overview, .two { grid-template-columns: 1fr; }
  nav { display: none; }
}
@media print {
  body { background: #fff; color: #111; padding: 0; }
  .top, nav { display: none; }
  .card, .panel { background: #fff; border-color: #cbd5e1; break-inside: avoid; }
  .hint, .sub, .pmeta, footer { color: #475569; }
}
"""


def esc(value: object) -> str:
    return html_mod.escape(str(value))


def score_color(value: float) -> str:
    if value >= 85:
        return "#22c55e"
    if value >= 70:
        return "#eab308"
    if value >= 50:
        return "#f97316"
    return "#ef4444"


def grade_color(grade: str) -> str:
    return GRADE_COLORS.get(grade, "#475569")


def pill(text: str, color: str) -> str:
    return f'<span class="pill" style="background:{color}22;color:{color}">{esc(text)}</span>'


def axis_bars(result: LintResult) -> str:
    rows: list[str] = []
    for axis in AXES:
        value = result.score.axes[axis]
        rows.append(
            f'<div class="bar"><span class="name">{esc(axis)}</span>'
            f'<span class="track"><span class="fill" style="width:{value:.1f}%;'
            f'background:{score_color(value)}"></span></span>'
            f'<b>{value:.1f}</b></div>'
        )
    return "".join(rows)


def score_ring(total: float, grade: str, size: int = 132, stroke: int = 12) -> str:
    """A donut gauge for the mean score: inline SVG, no scripting."""
    centre = size / 2
    radius = (size - stroke) / 2
    circumference = 2 * math.pi * radius
    clamped = max(0.0, min(100.0, total))
    filled = circumference * clamped / 100.0
    color = score_color(total)
    return (
        f'<svg class="ring" width="{size}" height="{size}" viewBox="0 0 {size} {size}" '
        f'role="img" aria-label="mean score {total:.1f} out of 100">'
        f'<circle cx="{centre:.1f}" cy="{centre:.1f}" r="{radius:.1f}" fill="none" '
        f'stroke="#1b2436" stroke-width="{stroke}"/>'
        f'<circle cx="{centre:.1f}" cy="{centre:.1f}" r="{radius:.1f}" fill="none" '
        f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
        f'stroke-dasharray="{filled:.1f} {circumference - filled:.1f}" '
        f'transform="rotate(-90 {centre:.1f} {centre:.1f})"/>'
        f'<text x="{centre:.1f}" y="{centre - 4:.1f}" text-anchor="middle" '
        f'class="ring-value">{total:.1f}</text>'
        f'<text x="{centre:.1f}" y="{centre + 18:.1f}" text-anchor="middle" '
        f'class="ring-grade">{esc(grade)}</text>'
        "</svg>"
    )


def score_histogram(
    scores: Sequence[float], width: int = 440, height: int = 132
) -> str:
    """Counts of prompts per score band as inline SVG bars."""
    if not scores:
        return ""
    counts = [sum(1 for value in scores if low <= value < high) for low, high, _ in HIST_BUCKETS]
    peak = max(counts) or 1
    pad_x, pad_top, pad_bottom = 8, 22, 24
    band = (width - 2 * pad_x) / len(HIST_BUCKETS)
    bar_width = band - 12
    plot = height - pad_top - pad_bottom
    parts = [
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="score distribution histogram">'
    ]
    for index, (count, (_, _, label)) in enumerate(zip(counts, HIST_BUCKETS, strict=True)):
        bar_height = 0.0 if count == 0 else max(4.0, plot * count / peak)
        if count:
            x = pad_x + index * band + 6
            y = pad_top + (plot - bar_height)
            color = score_color((HIST_BUCKETS[index][0] + HIST_BUCKETS[index][1]) / 2)
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
                f'height="{bar_height:.1f}" rx="5" fill="{color}" fill-opacity="0.85"/>'
            )
            parts.append(
                f'<text x="{x + bar_width / 2:.1f}" y="{y - 6:.1f}" text-anchor="middle" '
                f'class="hist-count">{count}</text>'
            )
        parts.append(
            f'<text x="{pad_x + index * band + 6 + bar_width / 2:.1f}" y="{height - 6}" '
            f'text-anchor="middle" class="hist-label">{esc(label)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def rule_breakdown(items: Sequence[LintResult], limit: int = 8) -> str:
    """The most frequent findings across the corpus, worst rule first."""
    counts: Counter[str] = Counter()
    worst: dict[str, str] = {}
    for result in items:
        for issue in result.issues:
            counts[issue.rule] += 1
            seen = worst.get(issue.rule)
            if seen is None or SEVERITY_RANK[issue.severity] > SEVERITY_RANK[seen]:
                worst[issue.rule] = issue.severity
    if not counts:
        return '<p class="empty">No findings: every prompt passed every rule.</p>'
    top = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
    peak = top[0][1]
    rows: list[str] = []
    for code, count in top:
        color = SEVERITY_COLORS[worst[code]]
        width = count / peak * 100.0
        name = RULE_NAMES.get(code, "")
        rows.append(
            f'<div class="rb"><span class="code">{esc(code)}</span>'
            f'<span class="rname">{esc(name)}</span>'
            f'<span class="track"><span class="fill" style="width:{width:.1f}%;'
            f'background:{color}"></span></span>'
            f'<span class="count">{count}</span></div>'
        )
    return "".join(rows)


def _finding_rows(result: LintResult) -> str:
    if not result.issues:
        return '<p class="empty">No findings. Every rule passed.</p>'
    rows: list[str] = []
    for issue in result.issues:
        color = SEVERITY_COLORS[issue.severity]
        rows.append(
            f'<div class="finding">{pill(issue.severity, color)}'
            f'<span class="floc">{esc(issue.rule)} L{issue.line}</span>'
            f'<span class="fmsg">{esc(issue.message)}'
            f'<div class="fhin">{esc(issue.hint)}</div></span></div>'
        )
    return "".join(rows)


def _prompt_panels(
    items: Sequence[LintResult], rows: Sequence[dict], labels: Sequence[str]
) -> str:
    order = sorted(range(len(items)), key=lambda index: (items[index].score.total, index))
    panels: list[str] = []
    for position, index in enumerate(order):
        result = items[index]
        row = rows[index]
        open_attr = " open" if position == 0 else ""
        name = labels[index]
        panels.append(
            f'<details class="panel" id="prompt-{index}"{open_attr}>'
            "<summary>"
            '<span class="caret">&#9656;</span>'
            f'<span class="pname mono">{esc(name)}</span>'
            f'{pill(row["grade"], grade_color(row["grade"]))}'
            f'<span class="pmeta">{row["tokens"]} tokens &middot; {row["findings"]} '
            f'finding{"s" if row["findings"] != 1 else ""}</span>'
            f'<span class="pscore" style="color:{score_color(row["score"])}">'
            f'{row["score"]:.1f}</span>'
            "</summary>"
            '<div class="panel-body">'
            f'{axis_bars(result)}{_finding_rows(result)}'
            "</div></details>"
        )
    return "".join(panels)


def _rule_reference() -> str:
    rows: list[str] = []
    for doc in RULE_DOCS:
        rows.append(
            f"<tr><td class=\"rule\">{esc(doc.code)}</td><td class=\"mono\">{esc(doc.name)}</td>"
            f"<td>{pill(doc.severity, SEVERITY_COLORS[doc.severity])}</td>"
            f"<td>{esc(doc.axis)}</td><td>{esc(doc.catches)}</td></tr>"
        )
    return (
        '<details class="panel section" id="rule-reference"><summary>'
        '<span class="caret">&#9656;</span>'
        f'<span class="pname">Rule reference</span>'
        f'<span class="pmeta">all {len(RULE_DOCS)} rules and what each one catches</span>'
        "</summary><div class=\"panel-body\"><table class=\"ref\">"
        '<tr><th>Code</th><th>Rule</th><th>Severity</th><th>Axis</th><th>What it catches</th></tr>'
        + "".join(rows)
        + "</table></div></details>"
    )


def render_html_report(results: Iterable[LintResult], version: str, title: str = "prompt-atlas report") -> str:
    """Render the full standalone HTML report."""
    items = list(results)
    rows = [summary_row(item) for item in items]
    labels = summary_labels(items)
    total = len(items)
    mean = round(sum(row["score"] for row in rows) / total, 1) if total else 0.0
    errors = sum(row["errors"] for row in rows)
    warnings = sum(row["warnings"] for row in rows)
    infos = sum(row["infos"] for row in rows)
    clean = sum(1 for row in rows if row["findings"] == 0)
    best_index = max(range(total), key=lambda index: items[index].score.total) if total else -1
    worst_index = min(range(total), key=lambda index: items[index].score.total) if total else -1
    limit = 60

    parts: list[str] = []
    parts.append("<!doctype html>")
    parts.append('<html lang="en"><head><meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append(f"<title>{esc(title)}</title>")
    parts.append(f"<style>{CSS}</style></head><body><div class=\"wrap\">")

    parts.append(
        '<div class="top"><div class="brand"><span class="mark"></span>prompt-atlas'
        f'<span class="ver">v{esc(version)}</span></div>'
        '<nav><a href="#overview">Overview</a><a href="#scores">Scores</a>'
        '<a href="#rules">Rules</a><a href="#findings">Findings</a></nav></div>'
    )
    parts.append("<h1>Prompt quality report</h1>")
    parts.append(
        '<p class="sub">Static lint and score for every prompt in one directory. '
        f"{total} prompt{'s' if total != 1 else ''} &middot; {errors} errors &middot; "
        f"{warnings} warnings &middot; {infos} infos &middot; {clean} clean.</p>"
    )

    parts.append('<div class="grid overview" id="overview">')
    parts.append(
        '<div class="card ring-card">'
        + score_ring(mean, letter_grade(mean))
        + '<div class="side"><h2>Mean score</h2>'
        + f'<div class="mean-label">over {total} prompt{"s" if total != 1 else ""}</div>'
        + '<div class="mean-note">Deterministic: the same bytes always produce the same '
          "number.</div></div></div>"
    )
    if total:
        best = items[best_index]
        worst = items[worst_index]
        parts.append(
            '<div class="card tile"><h2>Best prompt</h2>'
            f'<div class="value small">{esc(labels[best_index])}</div>'
            f'<div class="note">{best.score.total:.1f} &middot; grade {esc(best.score.grade)}</div></div>'
        )
        parts.append(
            '<div class="card tile"><h2>Needs work</h2>'
            f'<div class="value small">{esc(labels[worst_index])}</div>'
            f'<div class="note">{worst.score.total:.1f} &middot; grade {esc(worst.score.grade)}</div></div>'
        )
    else:
        parts.append(
            '<div class="card tile"><h2>Best prompt</h2><div class="value">-</div>'
            '<div class="note">no prompts in this report</div></div>'
        )
        parts.append(
            '<div class="card tile"><h2>Needs work</h2><div class="value">-</div>'
            '<div class="note">no prompts in this report</div></div>'
        )
    parts.append(
        '<div class="card tile"><h2>Clean prompts</h2>'
        f'<div class="value">{clean}<span class="pmeta"> / {total}</span></div>'
        f'<div class="note">{errors} errors and {warnings} warnings in total</div></div>'
    )
    parts.append("</div>")

    parts.append('<div class="grid two section">')
    parts.append(
        '<div class="card"><h2>Score distribution</h2>'
        + (score_histogram([row["score"] for row in rows]) or '<p class="empty">No scores to plot.</p>')
        + "</div>"
    )
    parts.append(
        '<div class="card" id="rules"><h2>Most frequent rules</h2>'
        + rule_breakdown(items)
        + "</div>"
    )
    parts.append("</div>")

    parts.append('<div class="card section" id="scores"><h2>Prompt scores</h2><table>')
    parts.append("<thead><tr><th>Prompt</th><th class=\"num\">Score</th><th>Grade</th>"
                 '<th class="num">Tokens</th><th class="num">Err</th><th class="num">Warn</th>'
                 '<th class="num">Info</th></tr></thead><tbody>')
    for anchor, (row, _result) in sorted(
        enumerate(zip(rows, items, strict=True)),
        key=lambda pair: (-pair[1][0]["score"], labels[pair[0]]),
    ):
        parts.append(
            f'<tr><td class="mono"><a href="#prompt-{anchor}" style="color:inherit;'
            f'text-decoration:none">{esc(labels[anchor])}</a>'
            f'<span class="meter"><span style="width:{row["score"]:.1f}%;'
            f'background:{score_color(row["score"])}"></span></span></td>'
            f'<td class="num" style="color:{score_color(row["score"])}">{row["score"]:.1f}</td>'
            f'<td>{pill(row["grade"], grade_color(row["grade"]))}</td>'
            f'<td class="num">{row["tokens"]}</td>'
            f'<td class="num">{row["errors"]}</td>'
            f'<td class="num">{row["warnings"]}</td>'
            f'<td class="num">{row["infos"]}</td></tr>'
        )
    parts.append("</tbody></table></div>")

    parts.append('<div class="section"><h3>Per-prompt detail</h3>')
    parts.append(_prompt_panels(items, rows, labels))
    parts.append("</div>")

    parts.append(_rule_reference())

    parts.append('<div class="card section" id="findings"><h2>Findings</h2><table>')
    parts.append(
        "<thead><tr><th>Prompt</th><th>Rule</th><th>Severity</th><th class=\"num\">Line</th>"
        "<th>Message</th><th>Suggested fix</th></tr></thead><tbody>"
    )
    shown = 0
    for result, name in zip(items, labels, strict=True):
        for issue in result.issues:
            if shown >= limit:
                break
            color = SEVERITY_COLORS[issue.severity]
            parts.append(
                f'<tr><td class="mono">{esc(name)}</td>'
                f'<td class="rule">{esc(issue.rule)}</td>'
                f"<td>{pill(issue.severity, color)}</td>"
                f'<td class="num">{issue.line}</td>'
                f"<td>{esc(issue.message)}</td>"
                f'<td class="hint">{esc(issue.hint)}</td></tr>'
            )
            shown += 1
    if shown == 0:
        parts.append('<tr><td colspan="6" class="hint">No findings. Every prompt passed every rule.</td></tr>')
    parts.append("</tbody></table></div>")
    parts.append(
        f'<footer>Generated by prompt-atlas <b>{esc(version)}</b>. Inline CSS and SVG only: '
        "no JavaScript, no network requests, safe to attach to a pull request. "
        "Scores are deterministic - the same bytes always produce the same number.</footer>"
    )
    parts.append("</div></body></html>")
    return "\n".join(parts)
