# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-23

### Added

- `prompt-atlas rules` - the 20-rule catalogue with axis, severity and what each
  rule catches; `--axis` and `--severity` filters, `--format md|json`.
- `prompt-atlas explain <code|name>` - why a rule exists, how to fix it, and a
  before/after example. Every snippet example is verified by the test suite.
- `lint --summary` - one row per prompt (score, grade, error / warning / info
  counts) without the full cards. Directory runs end with the same table, and
  prompts that share a frontmatter `name` are disambiguated by file name.
- `diff --max-changes` (default 12) - cap the line-change list in text mode.
- HTML report rebuilt: mean-score ring gauge, score distribution histogram,
  most-frequent-rules chart, collapsible per-prompt panels with axis bars and
  findings, and a rule reference. Inline CSS and SVG only, still no JavaScript
  and no network requests.

### Changed

- The report's duplicate prompt names, empty-result states and score colours are
  covered by new tests; `__version__` now lives in `prompt_atlas.version` so the
  CLI, the report footer and the library defaults cannot disagree.
- `lint` on a single prompt now prints "1 prompt" instead of "1 prompts".

## [1.0.0] - 2026-11-23

### Added

- `lint` command with 20 rules (PA001-PA020), `--fail-on` severity gate,
  `--min-score` gate, `--json` output and directory mode with a summary line.
- `score` command with the weighted six-axis 0-100 score, letter grade and the
  three highest-impact fixes with their point value.
- `diff` command with section-aware line changes, constraint deltas, polarity-
  flip detection and a tightening / loosening / mixed verdict plus risk note.
- `report` command emitting self-contained HTML, Markdown or JSON.
- Zero-dependency YAML-lite frontmatter parser with line-accurate errors and
  declared-vs-used variable validation.
- Library API (`lint_text`, `lint_file`, `diff_text`, `diff_files`,
  `render_html`, `render_markdown`, `render_json`).
- Benchmark harness (`python benchmarks/run.py`) that writes `results.json` and
  `RESULTS.md`, which is where the README performance table comes from.

### Notes

- Exit codes: 0 clean, 1 gate failed, 2 usage error.
- Python 3.10+, no runtime dependencies.
