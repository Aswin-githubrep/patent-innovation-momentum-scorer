import numpy as np
import pandas as pd
import pytest

from src.nlp.generate_embeddings import (
    build_metadata,
    generate_embeddings,
    validate_embedding_input,
)


class FakeEncoder:
    def encode(self, texts, **kwargs):
        assert kwargs["normalize_embeddings"] is True
        # Deterministic normalized 3D vectors for unit tests.
        return np.tile(np.array([[1.0, 0.0, 0.0]], dtype=np.float32), (len(texts), 1))


def sample_frame():
    return pd.DataFrame({
        "publication_number": ["US-1-A1", "WO-2-A1"],
        "family_id": ["100", "200"],
        "family_year": [2000, 2025],
        "document_text": ["Speech recognition interface", "Image processing method"],
    })


def test_generate_embeddings_returns_normalized_vectors_and_manifest():
    vectors, manifest = generate_embeddings(sample_frame(), model=FakeEncoder())
    assert vectors.shape == (2, 3)
    assert vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0)
    assert manifest["embedding_index"].tolist() == [0, 1]
    assert manifest["family_id"].tolist() == ["100", "200"]


def test_validate_embedding_input_rejects_duplicate_families():
    frame = sample_frame()
    frame.loc[1, "family_id"] = "100"
    with pytest.raises(ValueError, match="duplicates found"):
        validate_embedding_input(frame)


def test_validate_embedding_input_rejects_empty_document():
    frame = sample_frame()
    frame.loc[0, "document_text"] = " "
    with pytest.raises(ValueError, match="document_text"):
        validate_embedding_input(frame)


def test_generate_embeddings_rejects_invalid_batch_size():
    with pytest.raises(ValueError, match="batch_size"):
        generate_embeddings(sample_frame(), batch_size=0, model=FakeEncoder())


def test_generate_embeddings_rejects_non_finite_vectors():
    class BadEncoder:
        def encode(self, texts, **kwargs):
            return np.full((len(texts), 3), np.nan, dtype=np.float32)

    with pytest.raises(ValueError, match="NaN or infinite"):
        generate_embeddings(sample_frame(), model=BadEncoder())


def test_build_metadata_records_dimensions_and_model(tmp_path):
    vectors, manifest = generate_embeddings(sample_frame(), model=FakeEncoder())
    metadata = build_metadata(
        vectors, manifest, "test-model", tmp_path / "input.csv"
    )
    assert metadata["embedding_count"] == 2
    assert metadata["embedding_dimension"] == 3
    assert metadata["normalized"] is True
    assert metadata["model_name"] == "test-model"
