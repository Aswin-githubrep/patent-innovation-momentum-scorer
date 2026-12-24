"""Semantic search over cached PIMS patent-family embeddings."""
from __future__ import annotations
import argparse
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EMBEDDINGS = PROJECT_ROOT / "data" / "embeddings" / "pims_patent_embeddings.npy"
DEFAULT_MANIFEST = PROJECT_ROOT / "data" / "embeddings" / "pims_embedding_manifest.csv"
DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

def load_query_encoder(model_name: str = DEFAULT_MODEL, device: str | None = None) -> Any:
    """Load the same Sentence Transformer used for corpus embeddings."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model_name, device=device)

def load_search_index(embeddings_path: Path = DEFAULT_EMBEDDINGS,
                      manifest_path: Path = DEFAULT_MANIFEST) -> tuple[np.ndarray, pd.DataFrame]:
    """Load and validate cached embeddings and their row manifest."""
    if not embeddings_path.exists():
        raise FileNotFoundError(f"Embedding matrix not found: {embeddings_path}")
    if not manifest_path.exists():
        raise FileNotFoundError(f"Embedding manifest not found: {manifest_path}")
    embeddings = np.load(embeddings_path)
    manifest = pd.read_csv(manifest_path, dtype={"family_id": str, "publication_number": str})
    required = {"embedding_index", "publication_number", "family_id", "family_year"}
    missing = required - set(manifest.columns)
    if missing:
        raise ValueError(f"Manifest is missing columns: {sorted(missing)}")
    if embeddings.ndim != 2:
        raise ValueError(f"Expected a 2D embedding matrix; got shape {embeddings.shape}")
    if len(manifest) != embeddings.shape[0]:
        raise ValueError(f"Manifest rows ({len(manifest)}) do not match embedding rows ({embeddings.shape[0]})")
    actual_indices = pd.to_numeric(manifest["embedding_index"], errors="coerce").to_numpy()
    if not np.array_equal(actual_indices, np.arange(len(manifest))):
        raise ValueError("Manifest embedding_index must be sequential and match matrix row order")
    if not np.isfinite(embeddings).all():
        raise ValueError("Embedding matrix contains NaN or infinite values")
    return embeddings.astype(np.float32, copy=False), manifest

def search_patents(query: str, embeddings: np.ndarray, manifest: pd.DataFrame,
                   encoder: Any, top_k: int = 5) -> pd.DataFrame:
    """Return top-k patent families by cosine similarity to a text query."""
    query = str(query).strip()
    if not query:
        raise ValueError("Query must not be empty")
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    if embeddings.ndim != 2 or len(manifest) != embeddings.shape[0]:
        raise ValueError("Embedding matrix and manifest dimensions do not match")
    query_vector = encoder.encode([query], convert_to_numpy=True,
                                  normalize_embeddings=True, show_progress_bar=False)
    query_vector = np.asarray(query_vector, dtype=np.float32)
    if query_vector.shape != (1, embeddings.shape[1]):
        raise ValueError(f"Query embedding shape {query_vector.shape} does not match corpus dimension {embeddings.shape[1]}")
    if not np.isfinite(query_vector).all():
        raise ValueError("Query embedding contains NaN or infinite values")
    # Unit-normalized vectors make dot product equivalent to cosine similarity.
    scores = embeddings @ query_vector[0]
    count = min(top_k, len(scores))
    best_indices = np.argsort(-scores, kind="stable")[:count]
    results = manifest.iloc[best_indices].copy().reset_index(drop=True)
    results.insert(0, "rank", np.arange(1, count + 1))
    results["similarity_score"] = scores[best_indices]
    return results

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True, help="Natural-language patent search query")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--device", default=None, help="Optional: cpu, cuda, or mps")
    args = parser.parse_args()
    embeddings, manifest = load_search_index()
    encoder = load_query_encoder(device=args.device)
    results = search_patents(args.query, embeddings, manifest, encoder, args.top_k)
    columns = ["rank", "similarity_score", "publication_number", "family_id", "family_year"]
    print(f"\\nQuery: {args.query}\\n")
    print(results[[c for c in columns if c in results.columns]].to_string(
        index=False, float_format=lambda x: f"{x:.4f}"))

if __name__ == "__main__":
    main()
