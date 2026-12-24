
from pathlib import Path
import json
import pandas as pd

from src.processing.ops_parser import parse_ops_file


# Input and output directories
INPUT_DIR = Path(
    "data/raw/ops_related_cpc_test_2020_middle/bibliographic"
)

OUTPUT_FILE = Path(
    "data/interim/ops_related_cpc_2020_middle.csv"
)


# Columns that must remain identifiers (text)
IDENTIFIER_COLUMNS = [
    "publication_number",
    "country_code",
    "application_number",
    "family_id"
]

# Date columns
DATE_COLUMNS = [
    "publication_date",
    "application_date",
    "earliest_priority_date"
]

# Columns containing Python lists
LIST_COLUMNS = [
    "applicants",
    "inventors",
    "ipc_codes",
    "cpc_codes"
]


def process_bibliographic_files():

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    xml_files = sorted(INPUT_DIR.glob("*.xml"))

    if not xml_files:
        raise FileNotFoundError(
            f"No XML files found in {INPUT_DIR}"
        )

    print("XML files found:", len(xml_files))

    dataframes = []
    failed_files = []
    successful_files = 0

    # Process each XML file
    for index, xml_file in enumerate(xml_files, start=1):

        print(
            f"\n[{index}/{len(xml_files)}] "
            f"Processing {xml_file.name}"
        )

        try:
            df = parse_ops_file(xml_file)

            successful_files += 1

            if not df.empty:

                # Record source XML filename
                df["source_xml_file"] = xml_file.name

                dataframes.append(df)

                print("Records extracted:", len(df))

            else:
                print("No patent records found.")

        except Exception as error:

            failed_files.append({
                "file": xml_file.name,
                "error": str(error)
            })

            print("Processing failed:", error)

    if not dataframes:
        raise RuntimeError(
            "No patent records could be extracted."
        )

    # Combine all records
    combined_df = pd.concat(
        dataframes,
        ignore_index=True
    )

    records_before_deduplication = len(combined_df)

    # Preserve identifier columns as strings
    for column in IDENTIFIER_COLUMNS:
        combined_df[column] = (
            combined_df[column].astype("string")
        )

    # Convert dates into YYYY-MM-DD format
    invalid_dates = {}

    for column in DATE_COLUMNS:

        original = combined_df[column]

        converted = pd.to_datetime(
            original.astype("string"),
            format="%Y%m%d",
            errors="coerce"
        )

        invalid_dates[column] = int(
            (original.notna() & converted.isna()).sum()
        )

        combined_df[column] = converted.dt.strftime(
            "%Y-%m-%d"
        )

    # Remove duplicate publication documents
    combined_df = combined_df.drop_duplicates(
        subset=["publication_number"],
        keep="first"
    )

    # Serialize list columns for CSV storage
    for column in LIST_COLUMNS:

        combined_df[column] = combined_df[column].apply(
            lambda value: json.dumps(
                value if isinstance(value, list) else [],
                ensure_ascii=False
            )
        )

    # Save dataset
    combined_df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # Quality summary
    print("\n========== RELATED-CPC BATCH SUMMARY ==========")

    print("XML files found:", len(xml_files))
    print("Successfully processed files:", successful_files)
    print("Failed files:", len(failed_files))

    print(
        "Records before deduplication:",
        records_before_deduplication
    )

    print("Unique publications:", len(combined_df))

    print(
        "Unique patent families:",
        combined_df["family_id"].nunique()
    )

    print(
        "Missing abstracts:",
        combined_df["abstract"].isna().sum()
    )

    print(
        "Missing titles:",
        combined_df["title"].isna().sum()
    )

    print("Invalid date values:", invalid_dates)

    print("\nFailed files:", failed_files)

    print("\nDataset saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    process_bibliographic_files()
