"""Validate and normalize the family-level patent corpus for NLP.

Run from the project root:
    python -m src.nlp.preprocess_patents --input path/to/pims_nlp_sample.csv

The script writes a cleaned CSV to data/interim/pims_nlp_cleaned.csv by default.
It does not alter the source file or any existing PIMS analytical outputs.
"""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "interim" / "pims_nlp_cleaned.csv"
REQUIRED_COLUMNS = {
    "publication_number",
    "family_id",
    "family_year",
    "title_text",
    "abstract_text",
}
_WHITESPACE = re.compile(r"\s+")


def clean_text(value: object) -> str:
    """Decode HTML entities and normalize whitespace without removing content."""
    if value is None or pd.isna(value):
        return ""
    text = html.unescape(str(value))
    text = text.replace("\x00", " ")
    return _WHITESPACE.sub(" ", text).strip()


def prepare_corpus(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate the sample and create normalized title, abstract and document text."""
    missing_columns = REQUIRED_COLUMNS - set(frame.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    result = frame.copy()
    for column in ("publication_number", "family_id"):
        result[column] = result[column].map(clean_text)
        if result[column].eq("").any():
            count = int(result[column].eq("").sum())
            raise ValueError(f"{count} rows have empty {column} values")

    duplicate_families = result["family_id"].duplicated(keep=False)
    if duplicate_families.any():
        examples = result.loc[duplicate_families, "family_id"].drop_duplicates().head(5).tolist()
        raise ValueError(
            f"Expected one document per patent family; found "
            f"{int(duplicate_families.sum())} rows with duplicate family_id values. "
            f"Examples: {examples}"
        )

    duplicate_publications = result["publication_number"].duplicated(keep=False)
    if duplicate_publications.any():
        examples = result.loc[duplicate_publications, "publication_number"].drop_duplicates().head(5).tolist()
        raise ValueError(f"Duplicate publication_number values found: {examples}")

    result["title_text"] = result["title_text"].map(clean_text)
    result["abstract_text"] = result["abstract_text"].map(clean_text)

    missing_text = result["title_text"].eq("") | result["abstract_text"].eq("")
    if missing_text.any():
        raise ValueError(
            f"{int(missing_text.sum())} rows have an empty title_text or abstract_text"
        )

    result["family_year"] = pd.to_numeric(result["family_year"], errors="coerce")
    invalid_year = result["family_year"].isna() | ~result["family_year"].between(2000, 2025)
    if invalid_year.any():
        raise ValueError(f"{int(invalid_year.sum())} rows have invalid family_year values")
    result["family_year"] = result["family_year"].astype("int64")

    result["document_text"] = (
        result["title_text"] + ". " + result["abstract_text"]
    ).str.strip()
    result["document_char_count"] = result["document_text"].str.len()

    return result


def process_file(input_path: Path, output_path: Path) -> pd.DataFrame:
    """Load, validate, normalize and write the NLP corpus."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_path}")

    source = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    corpus = prepare_corpus(source)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    corpus.to_csv(output_path, index=False, encoding="utf-8-sig")
    return corpus


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="BigQuery sample CSV")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    corpus = process_file(args.input, args.output)
    print("NLP preprocessing completed.")
    print(f"Documents: {len(corpus):,}")
    print(f"Unique families: {corpus['family_id'].nunique():,}")
    print(f"Year range: {corpus['family_year'].min()}–{corpus['family_year'].max()}")
    print(f"Median document characters: {corpus['document_char_count'].median():,.0f}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
