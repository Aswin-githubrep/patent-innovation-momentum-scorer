"""Small deterministic tests for the OECD 2025 baseline classifier."""
import json
import pandas as pd

from src.processing.classify_ai_patents import (
    cpc_group_matches,
    compile_keyword_patterns,
    classify_record,
)

CORE = ["G06N3", "G06N5", "G06N7", "G06N20", "G06F18"]
RELATED = ["B60W30", "G06F17"]
KEYWORDS = [
    ("machine learning", "exact_phrase"),
    ("computer vision", "exact_phrase"),
    ("attention (...) transformer", "contextual_transformer_phrase"),
]

PATTERNS = compile_keyword_patterns(KEYWORDS)


def row(cpc, title="", abstract="", title_language="en", abstract_language="en"):
    return pd.Series({
        "cpc_codes": json.dumps(cpc),
        "title": title,
        "abstract": abstract,
        "title_language": title_language,
        "abstract_language": abstract_language,
    })


def test_core_cpc_qualifies_without_keyword():
    result = classify_record(row(["G06N3/08"], "A device", "A device."), CORE, RELATED, PATTERNS)
    assert result["ai_classification_oecd2025"] == "AI"
    assert result["ai_classification_reason"] == "core_cpc_match"


def test_related_cpc_requires_keyword():
    result = classify_record(row(["B60W30/06"], "Vehicle control", "A control apparatus."), CORE, RELATED, PATTERNS)
    assert result["ai_classification_oecd2025"] == "NOT_IDENTIFIED"


def test_related_cpc_and_keyword_qualifies():
    result = classify_record(row(["B60W30/06"], "Machine learning vehicle control", ""), CORE, RELATED, PATTERNS)
    assert result["ai_classification_oecd2025"] == "AI"
    assert "machine learning" in result["matched_ai_keywords"]


def test_group_boundary_prevents_prefix_collision():
    assert cpc_group_matches("G06T11/00", "G06T1") is False
    assert cpc_group_matches("G06T1/00", "G06T1") is True


def test_missing_text_with_related_cpc_is_review():
    result = classify_record(row(["B60W30/06"], "", "", "", ""), CORE, RELATED, PATTERNS)
    assert result["ai_classification_oecd2025"] == "REVIEW"
    assert result["ai_evidence_status"] == "insufficient_text_evidence"


def test_transformer_contextual_phrase():
    result = classify_record(
        row(["B60W30/06"], "Attention based neural architecture transformer", ""),
        CORE, RELATED, PATTERNS
    )
    assert result["ai_classification_oecd2025"] == "AI"
