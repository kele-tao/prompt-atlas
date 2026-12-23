"""Human-readable catalogue for the 20 rules.

`rules.py` owns the behaviour: each rule is a pure function that reports its
own code, severity and axis.  This module owns the documentation a reader
needs to act on a finding - what the rule catches, why it exists, how to fix
it, and a small before/after example - so `prompt-atlas rules`,
`prompt-atlas explain PA006` and the HTML report all read from one place.

The catalogue is not a second source of truth: `validate_catalog()` (and the
test suite) lints every `bad` example and asserts that the rule actually fires
with the documented axis and severity, then lints every `good` example and
asserts that the rule stays quiet.  A rule that changes behaviour without its
documentation following breaks the test, not a reader's trust.

PA009 (length) is the one entry without a literal example pair: its trigger is
a token count above 1,800 rather than a phrase, so its example is guidance
instead of a snippet (`example_kind="prose"`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .model import LintResult, PromptAtlasError
from .rules import RULE_NAMES


@dataclass(frozen=True)
class RuleDoc:
    """Documentation for one rule, rendered by the CLI and the HTML report."""

    code: str
    name: str
    axis: str
    severity: str
    catches: str
    why: str
    fix: str
    bad: str
    good: str
    example_kind: str = "snippet"

    def as_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "name": self.name,
            "axis": self.axis,
            "severity": self.severity,
            "catches": self.catches,
            "why": self.why,
            "fix": self.fix,
            "bad": self.bad,
            "good": self.good,
            "example_kind": self.example_kind,
        }


_THIRTEEN_BULLETS = "\n".join(
    "- Classify ticket %d into one of three categories." % number for number in range(1, 14)
)

_BULLET_WALL = "\n".join(
    "- Rule %d: answer the customer in at most two sentences." % number for number in range(1, 15)
)

_FRONTMATTER_DECLARED = "---\nname: triage\nvars: [customer_name]\n---\n"

RULE_DOCS: tuple[RuleDoc, ...] = (
    RuleDoc(
        code="PA001",
        name="vague-quantifier",
        axis="specificity",
        severity="warning",
        catches="'some', 'etc', 'as needed', 'a few' - nothing countable",
        why=(
            "A vague quantifier reads fine in review and means something different on every "
            "call. There is no way to test or reject an answer that produced 'some' items."
        ),
        fix="Replace the quantifier with a countable rule, e.g. 'at most 3 examples'.",
        bad="List some common failure modes and so on.",
        good="List at most 3 failure modes.",
    ),
    RuleDoc(
        code="PA002",
        name="ambiguous-verb",
        axis="clarity",
        severity="warning",
        catches="'handle the request' - no operation named",
        why=(
            "The model has to guess which of classify / summarise / extract / rewrite you meant, "
            "and different calls guess differently."
        ),
        fix="Name the operation: 'classify', 'summarise', 'extract', 'rewrite'.",
        bad="Handle the refund request politely.",
        good="Classify the refund request as approve, deny or escalate.",
    ),
    RuleDoc(
        code="PA003",
        name="missing-role",
        axis="structure",
        severity="warning",
        catches="no role framing in the opening lines",
        why=(
            "One sentence of role framing anchors tone, vocabulary and scope. Without it the "
            "model drifts toward generic assistant voice."
        ),
        fix="Start with 'You are a <role> that <job>.' so every later rule has a subject.",
        bad="# Task\nSummarise the ticket in two sentences.",
        good="You are a support triage analyst. You summarise each ticket in two sentences.",
    ),
    RuleDoc(
        code="PA004",
        name="missing-output-format",
        axis="specificity",
        severity="warning",
        catches="no output-format contract anywhere",
        why=(
            "A prompt without a shape produces prose on one call and a list on the next, which is "
            "the most common reason a prompt cannot be parsed downstream."
        ),
        fix="Add an 'Output format' line naming the exact shape, field names and the empty case.",
        bad="# Task\nSummarise the ticket in two sentences.",
        good='Return only JSON: {"category": string, "reply": string}.',
    ),
    RuleDoc(
        code="PA005",
        name="missing-example",
        axis="examples",
        severity="info",
        catches="no worked input/output example",
        why="One concrete example resolves more format ambiguity than a paragraph of description.",
        fix="Add one short input/output pair, even in a fenced block.",
        bad="# Task\nSummarise the ticket in two sentences.",
        good="Example:\nInput: my order never arrived\nOutput: delivery - late parcel",
    ),
    RuleDoc(
        code="PA006",
        name="contradictory-directive",
        axis="constraints",
        severity="error",
        catches="'be concise' + 'explain in detail' in one prompt",
        why=(
            "A contradiction is resolved per call, so behaviour becomes non-deterministic. A "
            "polarity flip is worse: the same action is both required and forbidden."
        ),
        fix="Pick one directive, or scope each to a different section.",
        bad="Be concise. Also explain every detail in depth.",
        good="Be concise: answer in at most 120 words.",
    ),
    RuleDoc(
        code="PA007",
        name="missing-stop-condition",
        axis="constraints",
        severity="warning",
        catches="no length bound, no stop rule",
        why="Without a stop condition the model decides when to stop, which is how answers become rambling.",
        fix="Add 'Stop after <n> bullets' or 'If the answer is not in the context, say so and stop.'",
        bad="# Task\nSummarise the ticket in two sentences.",
        good="Stop after 3 bullets.",
    ),
    RuleDoc(
        code="PA008",
        name="placeholder-collision",
        axis="structure",
        severity="error",
        catches="unbalanced {{ or two placeholder dialects",
        why=(
            "A renderer only substitutes the dialect it was built for; everything else is sent "
            "to the model as literal braces."
        ),
        fix="Close every '{{var}}' and use exactly one dialect in the whole file.",
        bad="Hi {{customer_name}, your order {{order_id}} is on the way.",
        good="Hi {{customer_name}}, your order {{order_id}} is on the way.",
    ),
    RuleDoc(
        code="PA009",
        name="prompt-too-long",
        axis="specificity",
        severity="warning",
        catches="over 1,800 tokens (warning) / 4,000 (error)",
        why=(
            "Every token in the system prompt is paid on every call, and long prompts bury the "
            "rule that actually matters under paragraphs that are no longer read carefully."
        ),
        fix="Move examples to a retrieval step and keep invariant rules under 2,000 tokens.",
        bad="a prompt whose estimated token count passes 1,800 (warning) or 4,000 (error)",
        good="the same rules with examples moved to a retrieval step, under 2,000 tokens",
        example_kind="prose",
    ),
    RuleDoc(
        code="PA010",
        name="undeclared-variable",
        axis="robustness",
        severity="error",
        catches="{{tone}} used but not declared under vars:",
        why="Nothing then tells the caller or the test suite which variables this template needs, so missing ones render as raw braces.",
        fix="Declare every placeholder under 'vars:' in the frontmatter.",
        bad="---\nname: triage\n---\nReply to {{customer_name}} in one sentence.",
        good=_FRONTMATTER_DECLARED + "Reply to {{customer_name}} in one sentence.",
    ),
    RuleDoc(
        code="PA011",
        name="unused-variable",
        axis="robustness",
        severity="warning",
        catches="declared under vars: but never referenced",
        why="A declared-but-unused variable is dead contract: callers keep supplying it and tests keep asserting it.",
        fix="Delete the declaration, or reference it with '{{name}}'.",
        bad="---\nname: triage\nvars: [customer_name, order_id]\n---\nReply to {{customer_name}}.",
        good=_FRONTMATTER_DECLARED + "Reply to {{customer_name}}.",
    ),
    RuleDoc(
        code="PA012",
        name="secret-or-pii",
        axis="robustness",
        severity="error",
        catches="email, phone, SSN, card, IPv4, API key, token",
        why="Prompt files get committed, logged and pasted into issue trackers; text pasted in 'for testing' outlives the test.",
        fix="Move it to a secret store or a fixture token and inject it at call time.",
        bad="If the message is unclear, email dana@example.com before replying.",
        good="If the customer name is missing, ask for it and stop.",
    ),
    RuleDoc(
        code="PA013",
        name="shouting",
        axis="clarity",
        severity="warning",
        catches="4+ ALL-CAPS words at 12%+ of the prompt",
        why="Emphasis is relative. When half the words are capitalised, none of them is emphasised.",
        fix="Keep caps for one hard constraint at most; use bold for the rest.",
        bad="ALWAYS ANSWER THE CUSTOMER QUICKLY AND ALWAYS RESPOND IN A FRIENDLY WAY.",
        good="Always answer the customer quickly; respond in a friendly way.",
    ),
    RuleDoc(
        code="PA014",
        name="instruction-count",
        axis="structure",
        severity="warning",
        catches="more than 12 instruction units",
        why="Compliance drops as the instruction list grows; past a dozen units the model starts dropping the middle.",
        fix="Merge related bullets and move stable policy into a referenced section.",
        bad="## Rules\n" + _THIRTEEN_BULLETS,
        good="## Rules\n- Classify the ticket into one of three categories.\n- Answer in at most 120 words.",
    ),
    RuleDoc(
        code="PA015",
        name="no-constraints",
        axis="constraints",
        severity="warning",
        catches="no must / never / at most anywhere",
        why="Without a hard constraint every answer passes, so there is nothing a reviewer can reject on.",
        fix="Add two constraints you would actually reject a response for.",
        bad="# Task\nSummarise the ticket in two sentences.",
        good="You must answer in at most 120 words.",
    ),
    RuleDoc(
        code="PA016",
        name="no-failure-mode",
        axis="robustness",
        severity="info",
        catches="nothing says what to do when input is missing",
        why="The failure path is where prompts improvise: without guidance the model invents a plausible answer instead of asking.",
        fix="Say what to return when input is missing: 'If the order ID is absent, ask for it and stop.'",
        bad="# Task\nSummarise the ticket in two sentences.",
        good="If the order id is missing, ask a clarifying question and stop.",
    ),
    RuleDoc(
        code="PA017",
        name="inconsistent-terminology",
        axis="clarity",
        severity="info",
        catches="'Order ID' and 'order id' in the same prompt",
        why="Two spellings of one concept read as two concepts, for the model and for the next reviewer.",
        fix="Pick one spelling and use it everywhere, including examples.",
        bad="Every ticket carries a TicketId. Ask for that TicketId if it is missing.",
        good="Summarise the ticket in two sentences and return JSON.",
    ),
    RuleDoc(
        code="PA018",
        name="bullet-wall",
        axis="structure",
        severity="info",
        catches="12+ bullets filling 70%+ of the lines",
        why="A prompt that is all bullets has no hierarchy - the model cannot tell the hard rule from the footnote.",
        fix="Group the bullets under 3-5 headings so the model sees a hierarchy.",
        bad=_BULLET_WALL,
        good="## Rules\n- Answer in at most two sentences.\n- Never promise a refund.",
    ),
    RuleDoc(
        code="PA019",
        name="no-input-spec",
        axis="robustness",
        severity="warning",
        catches="placeholders used, input shape never described",
        why="A template that does not describe its input is guesswork at runtime, and callers have to read the code to know what to pass.",
        fix="Add an 'Input' section: what each variable contains, its type and one example.",
        bad="Reply to {{customer_name}} using the template.",
        good="# Input\n{{customer_name}} (string): the name the customer gave at checkout.",
    ),
    RuleDoc(
        code="PA020",
        name="conflicting-formats",
        axis="structure",
        severity="info",
        catches="two output formats named in one contract",
        why="When a contract says 'return JSON or a markdown table', which one you get is call-dependent.",
        fix="State which format is the answer and which are only allowed inside it.",
        bad="Output format: return a markdown table or JSON.",
        good="Output format: return only JSON with two string fields.",
    ),
)

RULE_DOC_BY_CODE: dict[str, RuleDoc] = {doc.code: doc for doc in RULE_DOCS}


def lookup_rule(query: str) -> RuleDoc:
    """Find a rule by code ('PA006', 'pa006') or by name ('contradictory-directive')."""
    needle = query.strip()
    if needle.upper() in RULE_DOC_BY_CODE:
        return RULE_DOC_BY_CODE[needle.upper()]
    lowered = needle.lower()
    for doc in RULE_DOCS:
        if doc.name == lowered:
            return doc
    raise PromptAtlasError(
        f"unknown rule: {query} (use a code PA001-PA{len(RULE_DOCS):03d} or a rule name)"
    )


def validate_catalog(lint_text: Callable[[str], LintResult]) -> list[str]:
    """Self-check the catalogue against the real rule behaviour.

    `lint_text` is injected by the caller (the library function) so this module
    stays free of import cycles.  Returns a list of human-readable problems;
    an empty list means every example does what its entry claims.
    """
    problems: list[str] = []
    for doc in RULE_DOCS:
        expected_name = RULE_NAMES.get(doc.code)
        if expected_name != doc.name:
            problems.append(f"{doc.code}: name {doc.name!r} != rules.py {expected_name!r}")
        if doc.example_kind != "snippet":
            continue
        fired = [issue for issue in lint_text(doc.bad).issues if issue.rule == doc.code]
        if not fired:
            problems.append(f"{doc.code}: bad example does not trigger the rule")
        elif fired[0].axis != doc.axis or fired[0].severity != doc.severity:
            problems.append(
                f"{doc.code}: bad example fired as {fired[0].severity}/{fired[0].axis}, "
                f"catalogue says {doc.severity}/{doc.axis}"
            )
        quiet = [issue for issue in lint_text(doc.good).issues if issue.rule == doc.code]
        if quiet:
            problems.append(f"{doc.code}: good example still triggers the rule")
    return problems
