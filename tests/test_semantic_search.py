import numpy as np
import pandas as pd
import pytest
from src.nlp.semantic_search import load_search_index, search_patents

class FakeQueryEncoder:
    def encode(self, texts, **kwargs):
        assert texts == ["speech recognition"]
        assert kwargs["normalize_embeddings"] is True
        return np.array([[1.0, 0.0, 0.0]], dtype=np.float32)

def sample_manifest():
    return pd.DataFrame({
        "embedding_index": [0, 1, 2],
        "publication_number": ["US-1-A1", "WO-2-A1", "JP-3-A1"],
        "family_id": ["100", "200", "300"],
        "family_year": [2000, 2010, 2020],
    })

def test_search_returns_highest_cosine_similarity_first():
    vectors = np.array([[1.,0.,0.], [0.,1.,0.], [.8,.6,0.]], dtype=np.float32)
    result = search_patents("speech recognition", vectors, sample_manifest(),
                            FakeQueryEncoder(), top_k=2)
    assert result["publication_number"].tolist() == ["US-1-A1", "JP-3-A1"]
    assert result["rank"].tolist() == [1, 2]
    assert result.iloc[0]["similarity_score"] == pytest.approx(1.0)

def test_search_rejects_empty_query():
    with pytest.raises(ValueError, match="Query must not be empty"):
        search_patents(" ", np.eye(3, dtype=np.float32), sample_manifest(), FakeQueryEncoder())

def test_search_rejects_zero_top_k():
    with pytest.raises(ValueError, match="top_k"):
        search_patents("speech recognition", np.eye(3, dtype=np.float32),
                       sample_manifest(), FakeQueryEncoder(), top_k=0)

def test_search_rejects_embedding_dimension_mismatch():
    class WrongDimensionEncoder:
        def encode(self, texts, **kwargs):
            return np.array([[1., 0.]], dtype=np.float32)
    with pytest.raises(ValueError, match="does not match corpus dimension"):
        search_patents("speech recognition", np.eye(3, dtype=np.float32),
                       sample_manifest(), WrongDimensionEncoder())

def test_load_search_index_checks_manifest_alignment(tmp_path):
    embeddings_path = tmp_path / "embeddings.npy"
    manifest_path = tmp_path / "manifest.csv"
    np.save(embeddings_path, np.eye(2, dtype=np.float32))
    sample_manifest().to_csv(manifest_path, index=False)
    with pytest.raises(ValueError, match="do not match"):
        load_search_index(embeddings_path, manifest_path)
