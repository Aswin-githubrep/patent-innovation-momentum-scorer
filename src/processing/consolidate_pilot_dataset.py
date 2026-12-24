from pathlib import Path
import ast
import json

import pandas as pd


# Run from the project root:
# python -m src.processing.consolidate_pilot_dataset

INPUT_FILES = [
    "data/interim/ops_related_cpc_2010.csv",
    "data/interim/ops_related_cpc_2020.csv",
    "data/interim/ops_related_cpc_2020_page2.csv",
    "data/interim/ops_related_cpc_2020_page3.csv",
    "data/interim/ops_related_cpc_2020_middle.csv",
    "data/interim/ops_related_cpc_2000_2025.csv",
    "data/interim/ops_patents_batch.csv",
    "data/interim/parsed_patents.csv",  # New DOCDB sample
]

OUTPUT_FILE = Path("data/interim/pilot_patents_consolidated_v2.csv")

# These fields can contain Python-list strings, JSON strings, or actual lists.
LIST_COLUMNS = [
    "ipc_codes",
    "cpc_codes",
    "applicants",
    "inventors",
    "title_variants",
    "abstract_variants",
    "family_publications",
]

DATE_COLUMNS = [
    "publication_date",
    "application_date",
    "earliest_priority_date",
]


def is_missing(value):
    """Safely check missing scalar values without breaking on lists."""
    if value is None:
        return True

    if isinstance(value, float) and pd.isna(value):
        return True

    if isinstance(value, str) and value.strip() == "":
        return True

    return False


def parse_list_value(value):
    """Convert supported list representations into a Python list."""
    if is_missing(value):
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, tuple):
        return list(value)

    if not isinstance(value, str):
        return [value]

    value = value.strip()

    # JSON list
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass

    # Python list representation, e.g. ['G06N 3/08']
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, (list, tuple)):
            return list(parsed)
    except (ValueError, SyntaxError):
        pass

    # Legacy semicolon-separated values
    if ";" in value:
        return [item.strip() for item in value.split(";") if item.strip()]

    return [value]


def normalize_list_column(value):
    """Serialize list-like fields consistently as JSON."""
    parsed = parse_list_value(value)
    return json.dumps(parsed, ensure_ascii=False)


def normalize_date(value):
    """
    Normalize YYYYMMDD and ISO-like date values to YYYY-MM-DD.
    Invalid or missing dates remain blank.
    """
    if is_missing(value):
        return ""

    value = str(value).strip()

    if len(value) == 8 and value.isdigit():
        parsed = pd.to_datetime(value, format="%Y%m%d", errors="coerce")
    else:
        parsed = pd.to_datetime(value, errors="coerce")

    if pd.isna(parsed):
        return ""

    return parsed.strftime("%Y-%m-%d")


def load_input_file(file_path):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    # Record which input file contributed each row.
    df["dataset_source"] = path.stem

    # Preserve an existing XML filename if present.
    if "source_xml_file" not in df.columns:
        df["source_xml_file"] = ""

    # The parsed_patents.csv file is the DOCDB sample output.
    if path.name == "parsed_patents.csv":
        df["dataset_source"] = "docdb_sample"
        df["source_xml_file"] = (
            "DOCDB-202538-Amend-PubDate20250912AndBefore-IN-0001.xml"
        )

    return df


def main():
    frames = []

    print("Loading input datasets...")

    for file_path in INPUT_FILES:
        df = load_input_file(file_path)
        print(f"  {file_path}: {len(df)} records")
        frames.append(df)

    # Concatenate while preserving the union of all columns.
    combined = pd.concat(frames, ignore_index=True, sort=False)

    if "publication_number" not in combined.columns:
        raise KeyError("Required column 'publication_number' is missing.")

    # Normalize publication identifiers without altering their content.
    combined["publication_number"] = (
        combined["publication_number"].astype(str).str.strip()
    )

    missing_publication = (
        combined["publication_number"].eq("")
        | combined["publication_number"].eq("nan")
    )

    if missing_publication.any():
        print(
            f"WARNING: {missing_publication.sum()} records have no "
            "publication number and will be excluded."
        )
        combined = combined.loc[~missing_publication].copy()

    # Normalize date fields only when they exist.
    for column in DATE_COLUMNS:
        if column in combined.columns:
            combined[column] = combined[column].apply(normalize_date)

    # Normalize list-valued columns only when present.
    for column in LIST_COLUMNS:
        if column in combined.columns:
            combined[column] = combined[column].apply(normalize_list_column)

    # Keep a count of duplicate publication records before deduplication.
    duplicate_mask = combined["publication_number"].duplicated(keep=False)
    duplicate_rows = combined.loc[duplicate_mask].copy()

    if not duplicate_rows.empty:
        print("\nDuplicate publication numbers detected:")
        print(
            duplicate_rows["publication_number"]
            .value_counts()
            .to_string()
        )

    # Keep the first occurrence, preserving the original v1 source ordering.
    before_deduplication = len(combined)
    combined = combined.drop_duplicates(
        subset=["publication_number"],
        keep="first",
    ).copy()

    removed = before_deduplication - len(combined)

    # Final basic integrity checks.
    if combined["publication_number"].duplicated().any():
        raise AssertionError("Duplicate publication numbers remain.")

    if "family_id" in combined.columns:
        missing_families = combined["family_id"].astype(str).str.strip().eq("").sum()
    if missing_families:
        print(f"WARNING: {missing_families} records have no family ID.")

    # Keep provenance columns near the front.
    front_columns = [
        "publication_number",
        "family_id",
        "dataset_source",
        "source_xml_file",
    ]
    front_columns = [
        column for column in front_columns if column in combined.columns
    ]
    remaining_columns = [
        column for column in combined.columns if column not in front_columns
    ]
    combined = combined[front_columns + remaining_columns]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("\n" + "=" * 55)
    print("CONSOLIDATION SUMMARY")
    print("=" * 55)
    print(f"Records before deduplication : {before_deduplication}")
    print(f"Duplicate rows removed      : {removed}")
    print(f"Final unique publications   : {len(combined)}")
    print(f"Unique families             : {combined['family_id'].nunique() if 'family_id' in combined.columns else 'N/A'}")
    print(f"Output                      : {OUTPUT_FILE}")

    print("\nRecords by source:")
    print(combined["dataset_source"].value_counts().to_string())

    print("\nMissing-value summary:")
    for column in [
        "publication_date",
        "application_number",
        "family_id",
        "title",
        "abstract",
        "ipc_codes",
        "cpc_codes",
    ]:
        if column in combined.columns:
            missing = combined[column].astype(str).str.strip().eq("").sum()
            print(f"  {column}: {missing}/{len(combined)} missing")


if __name__ == "__main__":
    main()