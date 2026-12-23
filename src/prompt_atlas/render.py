"""Terminal rendering: lint cards, score cards, diff reviews and rule docs.

Everything returns a plain string so tests can assert on it with colour
disabled.  Layout is fixed-width and deterministic: no locale, no clock, no
terminal-width probing.
"""

from __future__ import annotations

import textwrap
from collections.abc import Sequence

from .catalog import RuleDoc
from .differ import DiffResult
from .model import AXES, LintResult
from .reporters import summary_labels
from .theme import Theme, colored_score, severity_tag

BAR_WIDTH = 24
FILL = "#"
EMPTY = "."

AXIS_HINTS = {
    "clarity": "unambiguous language",
    "specificity": "measurable requirements",
    "structure": "sections and ordering",
    "constraints": "hard limits and scope",
    "examples": "worked input/output pairs",
    "robustness": "variables, PII, failure modes",
}


def bar(value: float, width: int = BAR_WIDTH) -> str:
    """A deterministic ASCII meter for a 0-100 value."""
    filled = max(0, min(width, round(value / 100.0 * width)))
    return FILL * filled + EMPTY * (width - filled)


def plural(count: int, singular: str, plural_form: str = "") -> str:
    if count == 1:
        return f"{count} {singular}"
    return f"{count} {plural_form or singular + chr(115)}"


def _header(theme: Theme, result: LintResult) -> list[str]:
    document = result.document
    meta = document.meta
    name = str(meta.get("name") or result.path)
    version = meta.get("version")
    model = meta.get("model")
    facts = [f"{document.token_count} tokens", plural(len(document.sections), "section")]
    if version:
        facts.insert(0, f"v{version}")
    if model:
        facts.append(str(model))
    return [
        theme.heading("prompt-atlas"),
        "  " + theme.bold(name) + theme.grey("  " + " | ".join(facts)),
        "",
    ]


def render_findings(result: LintResult, theme: Theme, limit: int = 40) -> list[str]:
    issues = result.issues
    lines: list[str] = []
    if not issues:
        lines.append("  " + theme.green("No findings. Nothing to fix."))
        return lines
    counts = {
        "error": sum(1 for i in issues if i.severity == "error"),
        "warning": sum(1 for i in issues if i.severity == "warning"),
        "info": sum(1 for i in issues if i.severity == "info"),
    }
    summary = ", ".join(
        f"{count} {name}" + ("" if count == 1 else "s")
        for name, count in counts.items()
        if count
    )
    lines.append(theme.heading(f"  Findings  ({summary})"))
    for issue in issues[:limit]:
        tag = severity_tag(theme, issue.severity)
        line = f"    {tag}  {theme.cyan(issue.rule)}  L{issue.line:<4} {issue.message}"
        lines.append(line)
        lines.append(theme.grey("           -> " + issue.hint))
    if len(issues) > limit:
        lines.append(theme.grey(f"    ... {len(issues) - limit} more findings (raise --max-findings)"))
    return lines


def render_score_block(result: LintResult, theme: Theme) -> list[str]:
    score = result.score
    lines = [
        "",
        "  "
        + theme.heading("Score  ")
        + theme.bold(colored_score(theme, score.total))
        + theme.grey(" / 100  ")
        + theme.bold(score.grade),
    ]
    for axis in AXES:
        value = score.axes[axis]
        lines.append(
            f"    {axis:<12} {theme.cyan(bar(value))} {colored_score(theme, value):>5}  "
            + theme.grey(AXIS_HINTS[axis])
        )
    return lines


def render_fixes(result: LintResult, theme: Theme) -> list[str]:
    fixes = result.score.fixes
    if not fixes:
        return []
    lines = ["", "  " + theme.heading("Top fixes")]
    for index, fix in enumerate(fixes, start=1):
        lines.append(
            f"    {index}. {theme.cyan(str(fix['rule']))}  +{fix['impact']:.1f} pts  {fix['message']}"
        )
        lines.append(theme.grey("       " + str(fix["fix"])))
    return lines


def render_lint(result: LintResult, theme: Theme, max_findings: int = 40) -> str:
    """Render the full lint card: header, findings, score and top fixes."""
    lines: list[str] = []
    lines.extend(_header(theme, result))
    lines.extend(render_findings(result, theme, max_findings))
    lines.extend(render_score_block(result, theme))
    lines.extend(render_fixes(result, theme))
    lines.append("")
    return "\n".join(lines)


def render_score(result: LintResult, theme: Theme) -> str:
    """Render only the score card, used by the score subcommand."""
    lines: list[str] = []
    lines.extend(_header(theme, result))
    lines.extend(render_score_block(result, theme))
    lines.extend(render_fixes(result, theme))
    lines.append("")
    return "\n".join(lines)


def _verdict_color(theme: Theme, verdict: str) -> str:
    if verdict == "tightening":
        return theme.yellow(verdict.upper())
    if verdict == "loosening":
        return theme.red(verdict.upper())
    if verdict == "mixed":
        return theme.magenta(verdict.upper())
    return theme.green(verdict.upper())


def render_diff(result: DiffResult, theme: Theme, limit: int = 30) -> str:
    """Render a section-aware diff review card."""
    lines: list[str] = [
        theme.heading("prompt-atlas diff"),
        "  " + theme.bold(result.old_path) + theme.grey("  ->  ") + theme.bold(result.new_path),
        "",
        "  " + theme.heading("Verdict  ")
        + _verdict_color(theme, result.verdict)
        + theme.grey(f"   risk: {result.risk}"),
        "  " + theme.grey(result.risk_note),
        "",
        "  " + theme.heading("Changes"),
        f"    sections  {theme.green('+' + str(len(result.sections_added)))} added  "
        f"{theme.red('-' + str(len(result.sections_removed)))} removed  "
        f"{theme.yellow('~' + str(len(result.sections_modified)))} modified",
        f"    lines     {theme.green('+' + str(result.added))} added  "
        f"{theme.red('-' + str(result.removed))} removed",
        f"    tokens    {result.token_delta:+d}   score {result.score_delta:+.1f}",
    ]
    if result.constraints_added or result.constraints_removed:
        lines.append("")
        lines.append("  " + theme.heading("Constraint delta"))
        for text in result.constraints_added[:limit]:
            lines.append("    " + theme.green("+ ") + text)
        for text in result.constraints_removed[:limit]:
            lines.append("    " + theme.red("- ") + text)
    if result.polarity_flips:
        lines.append("")
        lines.append("  " + theme.heading("Polarity flips"))
        for flip in result.polarity_flips:
            lines.append("    " + theme.magenta("! ") + theme.grey(f"[{flip.section}]"))
            lines.append("      " + theme.red("- " + flip.old_text[:96]))
            lines.append("      " + theme.green("+ " + flip.new_text[:96]))
            lines.append(theme.grey("      shared objects: " + ", ".join(flip.objects)))
    if result.changes:
        lines.append("")
        lines.append("  " + theme.heading("Line changes"))
        for change in result.changes[:limit]:
            marker = {"added": theme.green("+"), "removed": theme.red("-")}.get(change.kind, " ")
            where = theme.grey(f"[{change.section[:28]}]")
            lines.append(f"    {marker} {where} {change.text[:96]}")
        if len(result.changes) > limit:
            lines.append(
                theme.grey(
                    f"    ... {len(result.changes) - limit} more changes (raise --max-changes)"
                )
            )
    lines.append("")
    return "\n".join(lines)


def truncate(text: str, width: int) -> str:
    """Cut `text` to `width` characters, marking the cut with '...'."""
    if width <= 3 or len(text) <= width:
        return text[:width]
    return text[: width - 3].rstrip() + "..."


def _painted(theme: Theme, text: str, severity: str) -> str:
    """Colour `text` by severity, keeping the padding inside the colour run."""
    if severity == "error":
        return theme.red(text)
    if severity == "warning":
        return theme.yellow(text)
    return theme.grey(text)


def _score_cell(theme: Theme, total: float, width: int = 5) -> str:
    """A right-aligned score cell that stays aligned when colour is on."""
    plain = f"{total:{width}.1f}"
    if total >= 85:
        return theme.green(plain)
    if total >= 70:
        return theme.yellow(plain)
    return theme.red(plain)


def render_summary_table(
    results: Sequence[LintResult], theme: Theme, labels: Sequence[str] | None = None
) -> list[str]:
    """One line per prompt, worst score first: the table part of a directory run."""
    names = list(labels) if labels is not None else summary_labels(results)
    rows = sorted(
        zip(results, names, strict=True), key=lambda pair: (pair[0].score.total, pair[1])
    )
    name_width = min(40, max([len("PROMPT")] + [len(name) for _, name in rows]))
    out = [
        f"    {'PROMPT':<{name_width}}  {'SCORE':>5}  {'GRADE':<5}  {'ERR':>3}  {'WARN':>4}  {'INFO':>4}",
    ]
    for result, name in rows:
        out.append(
            f"    {truncate(name, name_width):<{name_width}}  "
            f"{_score_cell(theme, result.score.total)}  "
            f"{result.score.grade:<5}  "
            f"{_painted(theme, f'{len(result.errors):>3}', 'error')}  "
            f"{_painted(theme, f'{len(result.warnings):>4}', 'warning')}  "
            f"{_painted(theme, f'{len(result.infos):>4}', 'info')}"
        )
    return out


def _wrapped(text: str, width: int, indent: str) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        if len(paragraph) <= width:
            lines.append(indent + paragraph)
            continue
        lines.extend(indent + part for part in textwrap.wrap(paragraph, width=width))
    return lines


def render_rules_table(docs: Sequence[RuleDoc], theme: Theme) -> str:
    """The rule catalogue as an aligned table, used by `prompt-atlas rules`."""
    name_width = max(len("RULE"), max(len(doc.name) for doc in docs))
    lines = [
        theme.heading("prompt-atlas rules")
        + theme.grey(f"  {plural(len(docs), 'rule')}"),
        "",
        f"    {'CODE':<5}  {'RULE':<{name_width}}  {'SEVERITY':<8}  {'AXIS':<12}  CATCHES",
    ]
    for doc in docs:
        lines.append(
            f"    {theme.cyan(doc.code)}  {doc.name:<{name_width}}  "
            f"{_painted(theme, f'{doc.severity:<8}', doc.severity)}  "
            f"{doc.axis:<12}  {doc.catches}"
        )
    lines.append("")
    lines.append(
        theme.grey("  Run 'prompt-atlas explain PA006' for the rationale, the fix and an example.")
    )
    return "\n".join(lines)


def render_rule_detail(doc: RuleDoc, theme: Theme) -> str:
    """One rule in full: severity, axis, rationale, fix and the before/after example."""
    label_bad = "Fires on" if doc.example_kind == "snippet" else "Fires on (rule of thumb)"
    label_good = "Stays quiet on" if doc.example_kind == "snippet" else "Stays quiet on"
    lines = [
        theme.heading("prompt-atlas explain"),
        "",
        f"  {theme.cyan(doc.code)}  {theme.bold(doc.name)}  "
        f"{_painted(theme, doc.severity, doc.severity)}  {theme.grey(doc.axis)}",
        f"  {doc.catches}",
        "",
        "  " + theme.heading("Why"),
    ]
    lines.extend(_wrapped(doc.why, 86, "    "))
    lines.append("")
    lines.append("  " + theme.heading("Fix"))
    lines.extend(_wrapped(doc.fix, 86, "    "))
    lines.append("")
    lines.append("  " + theme.red(label_bad))
    lines.extend(_wrapped(doc.bad, 86, "    "))
    lines.append("")
    lines.append("  " + theme.green(label_good))
    lines.extend(_wrapped(doc.good, 86, "    "))
    lines.append("")
    return "\n".join(lines)
