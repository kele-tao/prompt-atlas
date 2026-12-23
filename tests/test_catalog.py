"""The rule catalogue must describe the rules that actually run."""

from __future__ import annotations

import pytest

from prompt_atlas import RULE_DOCS, RULE_NAMES, lint_text, lookup_rule, validate_catalog
from prompt_atlas.model import AXES, PromptAtlasError
from prompt_atlas.rules import RULES


def test_every_rule_has_exactly_one_catalogue_entry():
    codes = [code for code, _, _ in RULES]
    assert [doc.code for doc in RULE_DOCS] == codes
    assert len(set(codes)) == len(RULE_DOCS) == 20


def test_catalogue_names_match_rules_module():
    for doc in RULE_DOCS:
        assert RULE_NAMES[doc.code] == doc.name


def test_catalogue_claims_are_verified_by_real_lint_runs():
    # Every `bad` example must fire the rule with the documented severity and
    # axis; every `good` example must leave that rule quiet.
    assert validate_catalog(lint_text) == []


def test_catalogue_axes_and_severities_are_valid():
    for doc in RULE_DOCS:
        assert doc.axis in AXES
        assert doc.severity in {"error", "warning", "info"}
        assert doc.catches and doc.why and doc.fix
        assert doc.bad and doc.good


def test_only_the_length_rule_uses_prose_examples():
    prose = [doc.code for doc in RULE_DOCS if doc.example_kind != "snippet"]
    assert prose == ["PA009"]
    for doc in RULE_DOCS:
        if doc.example_kind == "prose":
            assert "1,800" in doc.bad


def test_lookup_rule_accepts_code_case_and_name():
    assert lookup_rule("PA006").name == "contradictory-directive"
    assert lookup_rule("pa006").code == "PA006"
    assert lookup_rule("  PA001 ").code == "PA001"
    assert lookup_rule("vague-quantifier").code == "PA001"


def test_lookup_rule_names_the_valid_range_on_a_typo():
    with pytest.raises(PromptAtlasError) as excinfo:
        lookup_rule("PA900")
    assert "PA001-PA020" in str(excinfo.value)


def test_as_dict_is_stable_and_complete():
    doc = lookup_rule("PA012")
    payload = doc.as_dict()
    assert set(payload) == {
        "code", "name", "axis", "severity", "catches", "why", "fix", "bad", "good",
        "example_kind",
    }
    assert payload["severity"] == "error"
    assert payload["axis"] == "robustness"
