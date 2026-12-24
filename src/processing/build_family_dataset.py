"""
Build publication-level patent records into family-level PIMS datasets.

Run from project root:
    python -m src.processing.build_family_dataset

Input:
    data/interim/pilot_patents_ai_classified_v2.csv

Outputs:
    family_level_patents_v2.csv
    historical_family_dataset_v2.csv
    provisional_2026_family_dataset_v2.csv

Historical cohort: first publication year 2000-2025.
Provisional 2026 cohort: any publication dated 2026.
A family may appear in both cohorts.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "data" / "interim" / "pilot_patents_ai_classified_v2.csv"
OUTPUT_DIR = PROJECT_ROOT / "data" / "interim"

FAMILY_OUTPUT = OUTPUT_DIR / "family_level_patents_v2.csv"
HISTORICAL_OUTPUT = OUTPUT_DIR / "historical_family_dataset_v2.csv"
PROVISIONAL_OUTPUT = OUTPUT_DIR / "provisional_2026_family_dataset_v2.csv"


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    if isinstance(value, str) and value.strip().lower() in {"", "nan", "none", "null"}:
        return True
    return False


def parse_list(value: Any) -> list[Any]:
    """Parse JSON, Python-list, tuple, and semicolon-separated list values."""
    if is_missing(value):
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)

    raw = str(value).strip()
    if not raw:
        return []

    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass

    try:
        parsed = ast.literal_eval(raw)
        if isinstance(parsed, (list, tuple)):
            return list(parsed)
    except (ValueError, SyntaxError):
        pass

    if ";" in raw:
        return [part.strip() for part in raw.split(";") if part.strip()]
    return [raw]


def unique_values(series: pd.Series) -> list[str]:
    """Flatten list-like cells and preserve unique values in first-seen order."""
    values = []
    seen = set()

    for value in series:
        if is_missing(value):
            continue
        for item in parse_list(value):
            if isinstance(item, dict):
                text = item.get("text", "")
                language = item.get("language", "")
                item = f"{language}:{text}" if language else text
            item = str(item).strip()
            if item and item.lower() not in {"nan", "none", "null"} and item not in seen:
                seen.add(item)
                values.append(item)
    return values


def first_nonempty(series: pd.Series) -> str:
    for value in series:
        if not is_missing(value):
            return str(value).strip()
    return ""


def normalize_date(value: Any):
    """Parse YYYYMMDD and ISO-like dates explicitly."""
    if is_missing(value):
        return pd.NaT
    raw = str(value).strip()
    if len(raw) == 8 and raw.isdigit():
        return pd.to_datetime(raw, format="%Y%m%d", errors="coerce")
    return pd.to_datetime(raw, errors="coerce")


def classify_family(classifications: list[str]) -> str:
    """Project-level rule (not an OECD rule): AI > REVIEW > NOT_IDENTIFIED."""
    labels = {str(label).strip() for label in classifications}
    if "AI" in labels:
        return "AI"
    if "REVIEW" in labels:
        return "REVIEW"
    return "NOT_IDENTIFIED"


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}\nRun the revised AI classifier first."
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INPUT_FILE, dtype=str, keep_default_na=False)

    required = {
        "publication_number", "family_id", "publication_date",
        "earliest_priority_date", "ai_classification_oecd2025",
        "title", "abstract", "cpc_codes", "country_code",
        "matched_ai_keywords", "dataset_source",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns: {sorted(missing)}\n"
            f"Available columns: {list(df.columns)}"
        )

    # source_xml_file is optional for non-XML sources and older input schemas.
    if "source_xml_file" not in df.columns:
        df["source_xml_file"] = ""

    print("Input publications:", len(df))

    df["publication_date_parsed"] = df["publication_date"].apply(normalize_date)
    df["priority_date_parsed"] = df["earliest_priority_date"].apply(normalize_date)
    df["publication_year"] = df["publication_date_parsed"].dt.year.astype("Int64")
    df["priority_year"] = df["priority_date_parsed"].dt.year.astype("Int64")

    # Do not group missing family IDs together; use publication-level fallback.
    df["family_key"] = df["family_id"].astype(str).str.strip()
    missing_family = df["family_key"].str.lower().isin({"", "nan", "none", "null"})

    missing_publication = df["publication_number"].astype(str).str.strip().eq("")
    if missing_publication.any():
        raise ValueError(
            f"{int(missing_publication.sum())} rows lack publication_number; "
            "cannot create safe fallback family keys."
        )

    df.loc[missing_family, "family_key"] = (
        "PUBLICATION:" + df.loc[missing_family, "publication_number"].astype(str).str.strip()
    )
    print("Records without family IDs:", int(missing_family.sum()))

    family_rows = []

    for family_key, group in df.groupby("family_key", sort=False):
        classifications = group["ai_classification_oecd2025"].tolist()
        family_classification = classify_family(classifications)

        publication_years = sorted(
            int(year) for year in group["publication_year"].dropna().unique()
        )
        priority_years = sorted(
            int(year) for year in group["priority_year"].dropna().unique()
        )

        valid_priority_dates = group["priority_date_parsed"].dropna()
        earliest_priority_date = (
            valid_priority_dates.min().strftime("%Y-%m-%d")
            if not valid_priority_dates.empty else ""
        )

        cpc_groups = set()
        for value in group["cpc_codes"]:
            for code in parse_list(value):
                code = str(code).strip()
                if code:
                    cpc_groups.add(code.split("/")[0].replace(" ", ""))

        family_rows.append({
            "family_key": family_key,
            "family_id": first_nonempty(group["family_id"]),
            "publication_count": int(group["publication_number"].nunique()),
            "publication_numbers": json.dumps(unique_values(group["publication_number"]), ensure_ascii=False),
            "publication_years": json.dumps(publication_years),
            "first_publication_year": min(publication_years) if publication_years else None,
            "has_2026_publication": 2026 in publication_years,
            "earliest_priority_date": earliest_priority_date,
            "priority_year": min(priority_years) if priority_years else None,
            "authorities": json.dumps(unique_values(group["country_code"]), ensure_ascii=False),
            "title": first_nonempty(group["title"]),
            "abstract": first_nonempty(group["abstract"]),
            "cpc_groups": json.dumps(sorted(cpc_groups), ensure_ascii=False),
            "ai_classification_oecd2025": family_classification,
            "publication_classifications": json.dumps(
                sorted({str(label).strip() for label in classifications if str(label).strip()}),
                ensure_ascii=False,
            ),
            "matched_ai_keywords": json.dumps(
                unique_values(group["matched_ai_keywords"]), ensure_ascii=False
            ),
            "source_files": json.dumps(
                unique_values(group["source_xml_file"]), ensure_ascii=False
            ),
            "dataset_sources": json.dumps(
                unique_values(group["dataset_source"]), ensure_ascii=False
            ),
            "used_publication_fallback": family_key.startswith("PUBLICATION:"),
        })

    family_df = pd.DataFrame(family_rows)

    historical_df = family_df[
        family_df["first_publication_year"].between(2000, 2025)
    ].copy()

    # Any family with a 2026 publication belongs to the provisional cohort,
    # even if it also has earlier publications.
    provisional_df = family_df[
        family_df["has_2026_publication"].eq(True)
    ].copy()

    family_df.to_csv(FAMILY_OUTPUT, index=False, encoding="utf-8-sig")
    historical_df.to_csv(HISTORICAL_OUTPUT, index=False, encoding="utf-8-sig")
    provisional_df.to_csv(PROVISIONAL_OUTPUT, index=False, encoding="utf-8-sig")

    print("\n--- FAMILY DATASET SUMMARY ---")
    print("Input publications:", len(df))
    print("Unique publication numbers:", df["publication_number"].nunique())
    print("Unique families:", len(family_df))
    print("Historical families (first publication 2000-2025):", len(historical_df))
    print("Provisional 2026 families (any 2026 publication):", len(provisional_df))

    print("\nFamily classification counts:")
    print(family_df["ai_classification_oecd2025"].value_counts(dropna=False).to_string())

    print("\nFamilies with multiple publications:",
          int((family_df["publication_count"] > 1).sum()))
    print("Families with missing priority year:",
          int(family_df["priority_year"].isna().sum()))
    print("Families using publication fallback:",
          int(family_df["used_publication_fallback"].sum()))

    overlap = set(historical_df["family_key"]) & set(provisional_df["family_key"])
    print("Families appearing in both cohorts:", len(overlap))

    print("\nSaved files:")
    print(FAMILY_OUTPUT)
    print(HISTORICAL_OUTPUT)
    print(PROVISIONAL_OUTPUT)
    print("\nFamily-level dataset construction completed.")


if __name__ == "__main__":
    main()
