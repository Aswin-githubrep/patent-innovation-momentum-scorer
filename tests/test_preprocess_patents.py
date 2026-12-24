import pandas as pd
import pytest

from src.nlp.preprocess_patents import clean_text, prepare_corpus


def sample_frame():
    return pd.DataFrame({
        "publication_number": ["US-1-A1", "WO-2-A1"],
        "family_id": ["100", "200"],
        "family_year": [2000, 2025],
        "title_text": ["Speech &#39;recognition&#39;", "Image processor"],
        "abstract_text": ["A   speech\ninterface &amp; engine.", "A method for image processing."],
    })


def test_clean_text_decodes_entities_and_normalizes_whitespace():
    assert clean_text("  A &#39;test&#39;\n&amp;   example  ") == "A 'test' & example"


def test_prepare_corpus_builds_document_and_counts_characters():
    result = prepare_corpus(sample_frame())
    assert result.loc[0, "title_text"] == "Speech 'recognition'"
    assert result.loc[0, "abstract_text"] == "A speech interface & engine."
    assert result.loc[0, "document_text"] == "Speech 'recognition'. A speech interface & engine."
    assert result.loc[0, "document_char_count"] == len(result.loc[0, "document_text"])
    assert result["family_id"].is_unique


def test_prepare_corpus_rejects_duplicate_families():
    frame = sample_frame()
    frame.loc[1, "family_id"] = "100"
    with pytest.raises(ValueError, match="one document per patent family"):
        prepare_corpus(frame)


def test_prepare_corpus_rejects_missing_text():
    frame = sample_frame()
    frame.loc[0, "abstract_text"] = "  "
    with pytest.raises(ValueError, match="empty title_text or abstract_text"):
        prepare_corpus(frame)


def test_prepare_corpus_rejects_invalid_year():
    frame = sample_frame()
    frame.loc[0, "family_year"] = 1999
    with pytest.raises(ValueError, match="invalid family_year"):
        prepare_corpus(frame)
