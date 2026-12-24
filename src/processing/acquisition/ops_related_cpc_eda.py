
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Paths
# --------------------------------------------------

INPUT_FILE = Path("data/interim/ops_related_cpc_2000_2025.csv")

OUTPUT_DIR = Path("data/reports/ops_related_cpc_eda")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. Load data
# --------------------------------------------------

df = pd.read_csv(
    INPUT_FILE,
    dtype={
        "publication_number": "string",
        "application_number": "string",
        "family_id": "string",
    }
)

print("\n========== DATASET OVERVIEW ==========")
print(f"Rows: {len(df)}")
print(f"Columns: {len(df.columns)}")
print(f"Unique publications: {df['publication_number'].nunique()}")
print(f"Unique families: {df['family_id'].nunique()}")


# --------------------------------------------------
# 3. Missing values
# --------------------------------------------------

missing_report = pd.DataFrame({
    "column": df.columns,
    "missing_count": df.isna().sum().values,
    "missing_percentage": (
        df.isna().mean().values * 100
    ).round(2)
})

missing_report.to_csv(
    OUTPUT_DIR / "missing_values.csv",
    index=False
)

print("\n========== MISSING VALUES ==========")
print(missing_report.to_string(index=False))


# --------------------------------------------------
# 4. Date analysis
# --------------------------------------------------

date_columns = [
    "publication_date",
    "application_date",
    "earliest_priority_date"
]

for column in date_columns:
    if column in df.columns:
        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

for column in date_columns:
    if column in df.columns:
        year_column = column.replace("_date", "_year")
        df[year_column] = df[column].dt.year

        print(f"\n{column} distribution:")
        print(
            df[year_column]
            .value_counts(dropna=False)
            .sort_index()
        )

        df[year_column].value_counts(
            dropna=False
        ).sort_index().to_csv(
            OUTPUT_DIR / f"{year_column}_distribution.csv"
        )


# --------------------------------------------------
# 5. Country distribution
# --------------------------------------------------

country_counts = (
    df["country_code"]
    .value_counts(dropna=False)
    .rename_axis("country_code")
    .reset_index(name="record_count")
)

country_counts.to_csv(
    OUTPUT_DIR / "country_distribution.csv",
    index=False
)

print("\n========== COUNTRY DISTRIBUTION ==========")
print(country_counts.to_string(index=False))


# --------------------------------------------------
# 6. Language distribution
# --------------------------------------------------

for column in ["title_language", "abstract_language"]:
    language_counts = (
        df[column]
        .value_counts(dropna=False)
        .rename_axis("language")
        .reset_index(name="record_count")
    )

    language_counts.to_csv(
        OUTPUT_DIR / f"{column}_distribution.csv",
        index=False
    )

    print(f"\n{column}:")
    print(language_counts.to_string(index=False))


# --------------------------------------------------
# 7. CPC and IPC frequency
# --------------------------------------------------

def parse_list(value):
    if pd.isna(value):
        return []

    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


for column in ["cpc_codes", "ipc_codes"]:
    all_codes = []

    for value in df[column]:
        all_codes.extend(parse_list(value))

    code_counts = (
        pd.Series(all_codes, dtype="string")
        .value_counts()
        .rename_axis("classification_code")
        .reset_index(name="record_count")
    )

    code_counts.to_csv(
        OUTPUT_DIR / f"{column}_frequency.csv",
        index=False
    )

    print(f"\n========== TOP 15 {column.upper()} ==========")
    print(code_counts.head(15).to_string(index=False))


# --------------------------------------------------
# 8. Family-level checks
# --------------------------------------------------

family_report = pd.DataFrame({
    "metric": [
        "Total records",
        "Unique publications",
        "Unique families",
        "Publications with missing family ID",
    ],
    "value": [
        len(df),
        df["publication_number"].nunique(),
        df["family_id"].nunique(),
        df["family_id"].isna().sum(),
    ]
})

family_report.to_csv(
    OUTPUT_DIR / "family_quality_report.csv",
    index=False
)


# --------------------------------------------------
# 9. Visualizations
# --------------------------------------------------

# Publication year
if "publication_year" in df.columns:
    df["publication_year"].value_counts().sort_index().plot(
        kind="bar",
        title="Publication Year Distribution"
    )
    plt.xlabel("Publication year")
    plt.ylabel("Number of records")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "publication_year.png")
    plt.close()


# Application year
if "application_year" in df.columns:
    df["application_year"].value_counts().sort_index().plot(
        kind="bar",
        title="Application Year Distribution"
    )
    plt.xlabel("Application year")
    plt.ylabel("Number of records")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "application_year.png")
    plt.close()


# Language distribution
df["abstract_language"].value_counts().plot(
    kind="bar",
    title="Abstract Language Distribution"
)
plt.xlabel("Language")
plt.ylabel("Number of records")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "abstract_language.png")
plt.close()


print("\nEDA completed.")
print(f"Reports saved to: {OUTPUT_DIR}")
