
import json

import numpy as np
import pandas as pd
import pytest

from src.nlp import cluster_patents as cp


def synthetic_data():
    """Small deterministic dataset for testing the clustering pipeline."""
    embeddings = np.array([
        [1.0, 0.0, 0.0],
        [0.9, 0.1, 0.0],
        [0.0, 1.0, 0.0],
        [0.1, 0.9, 0.0],
        [0.0, 0.0, 1.0],
        [0.1, 0.0, 0.9],
    ], dtype=np.float32)

    data = pd.DataFrame({
        "family_id": ["F1", "F2", "F3", "F4", "F5", "F6"],
        "publication_number": ["P1", "P2", "P3", "P4", "P5", "P6"],
        "family_year": [2020, 2020, 2021, 2021, 2022, 2022],
        "document_text": [
            "neural network machine learning",
            "deep learning neural model",
            "image recognition visual processing",
            "computer vision image detection",
            "speech recognition audio processing",
            "voice signal speech analysis",
        ],
    })

    return embeddings, data


def test_cluster_embeddings_rejects_too_few_rows():
    x = np.ones((2, 3), dtype=np.float32)

    with pytest.raises(ValueError, match="At least three"):
        cp.cluster_embeddings(x)


def test_cluster_embeddings_rejects_invalid_dimensions():
    x = np.ones(6, dtype=np.float32)

    with pytest.raises(ValueError, match="At least three"):
        cp.cluster_embeddings(x)


def test_cluster_pipeline_on_synthetic_dataset(tmp_path, monkeypatch):
    embeddings, data = synthetic_data()

    # Deterministic stand-in for the UMAP + HDBSCAN result.
    coordinates = np.array([
        [0.0, 0.0],
        [0.1, 0.1],
        [1.0, 1.0],
        [1.1, 1.1],
        [2.0, 2.0],
        [2.1, 2.1],
    ])

    labels = np.array([0, 0, 1, 1, -1, -1], dtype=np.int64)

    monkeypatch.setattr(
        cp,
        "load_inputs",
        lambda: (embeddings, data.copy())
    )

    monkeypatch.setattr(
        cp,
        "cluster_embeddings",
        lambda x, min_cluster_size, min_samples: (coordinates, labels)
    )

    monkeypatch.setattr(cp, "OUT", tmp_path)

    cp.run(min_cluster_size=2, min_samples=1)

    output_path = tmp_path / "pims_patent_clusters.csv"
    summary_path = tmp_path / "pims_cluster_summary.csv"
    metadata_path = tmp_path / "pims_clustering_metadata.json"

    assert output_path.exists()
    assert summary_path.exists()
    assert metadata_path.exists()

    result = pd.read_csv(output_path, dtype={"family_id": str})

    expected_columns = {
        "family_id",
        "publication_number",
        "family_year",
        "document_text",
        "umap_x",
        "umap_y",
        "cluster_id",
        "cluster_keywords",
    }

    assert expected_columns.issubset(result.columns)

    # Every input family must appear exactly once.
    assert len(result) == len(data)
    assert result["family_id"].is_unique
    assert set(result["family_id"]) == set(data["family_id"])

    # Labels must be integers; -1 is the noise label.
    assert pd.api.types.is_integer_dtype(result["cluster_id"])
    assert set(result["cluster_id"]) == {0, 1, -1}

    noise = result[result["cluster_id"] == -1]
    assert (noise["cluster_keywords"] == "noise").all()

    with open(metadata_path, encoding="utf-8") as f:
        metadata = json.load(f)

    assert metadata["documents"] == 6
    assert metadata["clusters_excluding_noise"] == 2
    assert metadata["noise_documents"] == 2
    assert metadata["min_cluster_size"] == 2
    assert metadata["min_samples"] == 1


def test_cluster_keywords_excludes_noise():
    documents = [
        "neural network machine learning",
        "deep learning neural network",
        "image recognition computer vision",
    ]

    labels = np.array([0, 0, -1])

    keywords = cp.cluster_keywords(documents, labels)

    assert 0 in keywords
    assert -1 not in keywords
    assert isinstance(keywords[0], list)


def test_cluster_keywords_rejects_invalid_top_n():
    with pytest.raises(ValueError, match="top_n"):
        cp.cluster_keywords(["sample text"], np.array([0]), top_n=0)
