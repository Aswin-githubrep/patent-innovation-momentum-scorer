"""Generate and cache Sentence Transformer embeddings for PIMS patent families.

Run from the project root:
    python -m src.nlp.generate_embeddings

The default input is data/interim/pims_nlp_cleaned.csv. Outputs are written to
data/embeddings/ and are reproducible from the input corpus and model name.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "interim" / "pims_nlp_cleaned.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "embeddings"
DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REQUIRED_COLUMNS = {
    "publication_number",
    "family_id",
    "family_year",
    "document_text",
}


def load_sentence_transformer(model_name: str, device: str | None = None) -> Any:
    """Load the model lazily so tests and non-embedding commands need no torch import."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, device=device)


def validate_embedding_input(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate document identity and text before expensive model inference."""
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    data = frame.copy()
    for column in ("publication_number", "family_id", "document_text"):
        data[column] = data[column].fillna("").astype(str).str.strip()
        if data[column].eq("").any():
            raise ValueError(f"Empty values found in required column: {column}")

    if data["family_id"].duplicated().any():
        raise ValueError("Expected one document per family_id; duplicates found")
    if data["publication_number"].duplicated().any():
        raise ValueError("Duplicate publication_number values found")

    data["family_year"] = pd.to_numeric(data["family_year"], errors="coerce")
    if data["family_year"].isna().any():
        raise ValueError("Invalid family_year values found")
    data["family_year"] = data["family_year"].astype("int64")
    return data.reset_index(drop=True)


def generate_embeddings(
    frame: pd.DataFrame,
    model_name: str = DEFAULT_MODEL,
    batch_size: int = 64,
    device: str | None = None,
    model: Any | None = None,
) -> tuple[np.ndarray, pd.DataFrame]:
    """Encode documents as L2-normalized float32 vectors and return row manifest."""
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")

    data = validate_embedding_input(frame)
    encoder = model if model is not None else load_sentence_transformer(model_name, device)

    vectors = encoder.encode(
        data["document_text"].tolist(),
        batch_size=batch_size,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    embeddings = np.asarray(vectors, dtype=np.float32)

    if embeddings.ndim != 2 or embeddings.shape[0] != len(data):
        raise ValueError(
            f"Unexpected embedding shape {embeddings.shape}; "
            f"expected ({len(data)}, embedding_dimension)"
        )
    if not np.isfinite(embeddings).all():
        raise ValueError("Embeddings contain NaN or infinite values")

    norms = np.linalg.norm(embeddings, axis=1)
    if not np.allclose(norms, 1.0, atol=1e-3):
        raise ValueError("Expected normalized embeddings with unit L2 norm")

    manifest_columns = ["publication_number", "family_id", "family_year"]
    manifest = data[manifest_columns].copy()
    manifest.insert(0, "embedding_index", np.arange(len(manifest), dtype=np.int64))
    return embeddings, manifest


def build_metadata(
    embeddings: np.ndarray,
    manifest: pd.DataFrame,
    model_name: str,
    input_path: Path,
) -> dict[str, Any]:
    """Create metadata describing the embedding matrix and row mapping."""
    return {
        "model_name": model_name,
        "embedding_count": int(embeddings.shape[0]),
        "embedding_dimension": int(embeddings.shape[1]),
        "dtype": str(embeddings.dtype),
        "normalized": True,
        "similarity_metric": "cosine similarity (dot product for normalized vectors)",
        "input_file": str(input_path),
        "family_year_min": int(manifest["family_year"].min()),
        "family_year_max": int(manifest["family_year"].max()),
    }


def run_embedding_pipeline(
    input_path: Path = DEFAULT_INPUT,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    model_name: str = DEFAULT_MODEL,
    batch_size: int = 64,
    device: str | None = None,
    model: Any | None = None,
) -> tuple[np.ndarray, pd.DataFrame]:
    """Load cleaned corpus, generate embeddings and save reproducible artifacts."""
    if not input_path.exists():
        raise FileNotFoundError(f"Cleaned corpus not found: {input_path}")

    frame = pd.read_csv(input_path, dtype={"family_id": str, "publication_number": str})
    embeddings, manifest = generate_embeddings(
        frame,
        model_name=model_name,
        batch_size=batch_size,
        device=device,
        model=model,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    embeddings_path = output_dir / "pims_patent_embeddings.npy"
    manifest_path = output_dir / "pims_embedding_manifest.csv"
    metadata_path = output_dir / "pims_embedding_metadata.json"

    np.save(embeddings_path, embeddings)
    manifest.to_csv(manifest_path, index=False, encoding="utf-8-sig")
    metadata = build_metadata(embeddings, manifest, model_name, input_path)
    metadata["artifacts"] = {
        "embeddings": embeddings_path.name,
        "manifest": manifest_path.name,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("Embedding generation completed.")
    print(f"Documents: {embeddings.shape[0]:,}")
    print(f"Dimensions: {embeddings.shape[1]}")
    print(f"Model: {model_name}")
    print(f"Embeddings: {embeddings_path}")
    print(f"Manifest: {manifest_path}")
    print(f"Metadata: {metadata_path}")
    return embeddings, manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--device", default=None, help="Optional: cpu, cuda, or mps")
    args = parser.parse_args()

    run_embedding_pipeline(
        input_path=args.input,
        output_dir=args.output_dir,
        model_name=args.model,
        batch_size=args.batch_size,
        device=args.device,
    )


if __name__ == "__main__":
    main()
