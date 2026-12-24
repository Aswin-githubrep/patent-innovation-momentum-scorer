
import ast
import json
import re
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PATENTS_FILE = (
    PROJECT_ROOT / "data/interim/pilot_patents_ai_classified.csv"
)

MAPPING_FILE = (
    PROJECT_ROOT
    / "data/reference/ai_patent_reference_v2/cpc_technology_mapping.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data/interim"


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def normalise_cpc(value):
    """Normalise CPC formatting while preserving subgroup notation."""
    if pd.isna(value):
        return ""

    return re.sub(r"\s+", "", str(value).upper())


def cpc_root(value):
    """
    Convert CPC code to its main-group root.

    G06F40/20 -> G06F40
    B60W30/095 -> B60W30
    G06N3/08 -> G06N3
    """
    value = normalise_cpc(value)

    if "/" in value:
        return value.split("/")[0]

    return value


def parse_list(value):
    """Read list-like values stored in CSV cells."""
    if isinstance(value, list):
        return value

    if pd.isna(value):
        return []

    value = str(value).strip()

    if not value:
        return []

    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass

    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            return parsed
    except (ValueError, SyntaxError):
        pass

    return [
        item.strip()
        for item in value.split(";")
        if item.strip()
    ]


def find_column(df, candidates, description):
    """Find a column using possible column names."""
    for candidate in candidates:
        if candidate in df.columns:
            return candidate

    raise ValueError(
        f"Could not find {description} column.\n"
        f"Available columns: {list(df.columns)}"
    )


def safe_family_id(value, publication_number):
    """Use publication number if family ID is missing."""
    if pd.isna(value) or not str(value).strip():
        if pd.notna(publication_number):
            return f"PUB_{str(publication_number).strip()}"
        return None

    return str(value).strip()


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

patents = pd.read_csv(PATENTS_FILE)
mapping = pd.read_csv(MAPPING_FILE)

print("\nInput files loaded.")
print("Patent records:", len(patents))
print("Mapping rows:", len(mapping))


# --------------------------------------------------
# DETECT COLUMNS
# --------------------------------------------------

family_col = find_column(
    patents,
    ["family_id", "docdb_family_id"],
    "family ID"
)

publication_col = find_column(
    patents,
    ["publication_number", "publication_no"],
    "publication number"
)

cpc_col = find_column(
    patents,
    ["cpc_codes", "cpc", "cpc_classifications"],
    "CPC"
)

ai_col = find_column(
    patents,
    [
        "ai_classification_oecd2025",
        "ai_classification",
        "classification",
        "ai_status"
    ],
    "AI classification"
)

required_mapping_columns = [
    "cpc_group",
    "technology_id"
]

for column in required_mapping_columns:
    if column not in mapping.columns:
        raise ValueError(f"Mapping file is missing: {column}")


# --------------------------------------------------
# PREPARE MAPPING
# --------------------------------------------------

mapping["cpc_root"] = mapping["cpc_group"].apply(cpc_root)

mapping["technology_id"] = (
    mapping["technology_id"]
    .fillna("")
    .astype(str)
    .str.strip()
)

mapping_lookup = {}

for _, row in mapping.iterrows():

    root = row["cpc_root"]
    technology = row["technology_id"]

    if not root or not technology:
        continue

    mapping_lookup.setdefault(root, set()).add(technology)

mapped_cpc_roots = set(mapping_lookup.keys())


# --------------------------------------------------
# FILTER AI-IDENTIFIED PUBLICATIONS
# --------------------------------------------------

patents[ai_col] = (
    patents[ai_col]
    .astype(str)
    .str.strip()
    .str.upper()
)

ai_patents = patents[patents[ai_col] == "AI"].copy()

print("\nAI-identified publication records:", len(ai_patents))


# --------------------------------------------------
# EXTRACT CPC ROOTS AT PUBLICATION LEVEL
# --------------------------------------------------

publication_records = []

for _, row in ai_patents.iterrows():

    family_id = safe_family_id(
        row[family_col],
        row[publication_col]
    )

    cpc_values = parse_list(row[cpc_col])

    family_cpcs = {
        cpc_root(code)
        for code in cpc_values
        if cpc_root(code)
    }

    mapped_roots = family_cpcs.intersection(mapped_cpc_roots)
    unmapped_roots = family_cpcs - mapped_cpc_roots

    technologies = set()

    for root in mapped_roots:
        technologies.update(mapping_lookup[root])

    publication_records.append({
        "family_id": family_id,
        "publication_number": row[publication_col],
        "cpc_groups": sorted(family_cpcs),
        "mapped_cpc_groups": sorted(mapped_roots),
        "unmapped_cpc_groups": sorted(unmapped_roots),
        "technology_ids": sorted(technologies)
    })


# --------------------------------------------------
# FAMILY-LEVEL AGGREGATION
# --------------------------------------------------

publication_level = pd.DataFrame(publication_records)

if not publication_level.empty:

    family_level = (
        publication_level
        .groupby("family_id", as_index=False)
        .agg({
            "publication_number": lambda x: sorted(
                set(str(v) for v in x if pd.notna(v))
            ),
            "cpc_groups": lambda x: sorted(
                set(code for values in x for code in values)
            ),
            "mapped_cpc_groups": lambda x: sorted(
                set(code for values in x for code in values)
            ),
            "unmapped_cpc_groups": lambda x: sorted(
                set(code for values in x for code in values)
            ),
            "technology_ids": lambda x: sorted(
                set(code for values in x for code in values)
            )
        })
    )

else:
    family_level = pd.DataFrame(
        columns=[
            "family_id",
            "publication_number",
            "cpc_groups",
            "mapped_cpc_groups",
            "unmapped_cpc_groups",
            "technology_ids"
        ]
    )


# --------------------------------------------------
# FAMILY MAPPING STATUS
# --------------------------------------------------

def get_mapping_status(row):

    mapped = row["mapped_cpc_groups"]
    unmapped = row["unmapped_cpc_groups"]
    all_cpcs = row["cpc_groups"]

    if not all_cpcs or not mapped:
        return "UNMAPPED"

    if unmapped:
        return "PARTIALLY_MAPPED"

    return "FULLY_MAPPED"


family_level["mapping_status"] = (
    family_level.apply(get_mapping_status, axis=1)
)

family_level["has_technology_mapping"] = (
    family_level["mapped_cpc_groups"].apply(bool)
)

family_level["cpc_root_count"] = (
    family_level["cpc_groups"].apply(len)
)

family_level["mapped_cpc_root_count"] = (
    family_level["mapped_cpc_groups"].apply(len)
)

family_level["unmapped_cpc_root_count"] = (
    family_level["unmapped_cpc_groups"].apply(len)
)


# --------------------------------------------------
# COVERAGE SUMMARY
# --------------------------------------------------

total_ai_families = len(family_level)

fully_mapped = (
    int((family_level["mapping_status"] == "FULLY_MAPPED").sum())
    if total_ai_families else 0
)

partially_mapped = (
    int((family_level["mapping_status"] == "PARTIALLY_MAPPED").sum())
    if total_ai_families else 0
)

unmapped_families = (
    int((family_level["mapping_status"] == "UNMAPPED").sum())
    if total_ai_families else 0
)

mapped_families = fully_mapped + partially_mapped

family_coverage = (
    mapped_families / total_ai_families * 100
    if total_ai_families else 0
)

full_mapping_rate = (
    fully_mapped / total_ai_families * 100
    if total_ai_families else 0
)

partial_mapping_rate = (
    partially_mapped / total_ai_families * 100
    if total_ai_families else 0
)

unmapped_family_rate = (
    unmapped_families / total_ai_families * 100
    if total_ai_families else 0
)


# --------------------------------------------------
# CPC ROOT COVERAGE
# --------------------------------------------------

all_observed_roots = set(
    root
    for roots in family_level["cpc_groups"]
    for root in roots
)

observed_mapped_roots = all_observed_roots.intersection(
    mapped_cpc_roots
)

observed_unmapped_roots = (
    all_observed_roots - mapped_cpc_roots
)

distinct_root_coverage = (
    len(observed_mapped_roots) / len(all_observed_roots) * 100
    if all_observed_roots else 0
)


# --------------------------------------------------
# CPC OCCURRENCE COVERAGE
# Each root is counted once per family.
# --------------------------------------------------

total_cpc_occurrences = int(
    family_level["cpc_root_count"].sum()
)

mapped_cpc_occurrences = int(
    family_level["mapped_cpc_root_count"].sum()
)

unmapped_cpc_occurrences = (
    total_cpc_occurrences - mapped_cpc_occurrences
)

occurrence_coverage = (
    mapped_cpc_occurrences / total_cpc_occurrences * 100
    if total_cpc_occurrences else 0
)


summary = pd.DataFrame([{
    "ai_families": total_ai_families,
    "fully_mapped_families": fully_mapped,
    "partially_mapped_families": partially_mapped,
    "unmapped_families": unmapped_families,
    "family_mapping_coverage_percent": round(family_coverage, 2),
    "fully_mapped_family_rate_percent": round(full_mapping_rate, 2),
    "partially_mapped_family_rate_percent": round(partial_mapping_rate, 2),
    "unmapped_family_rate_percent": round(unmapped_family_rate, 2),
    "distinct_observed_cpc_roots": len(all_observed_roots),
    "distinct_mapped_cpc_roots": len(observed_mapped_roots),
    "distinct_unmapped_cpc_roots": len(observed_unmapped_roots),
    "distinct_cpc_root_coverage_percent": round(
        distinct_root_coverage, 2
    ),
    "total_family_cpc_occurrences": total_cpc_occurrences,
    "mapped_family_cpc_occurrences": mapped_cpc_occurrences,
    "unmapped_family_cpc_occurrences": unmapped_cpc_occurrences,
    "cpc_occurrence_coverage_percent": round(
        occurrence_coverage, 2
    )
}])


# --------------------------------------------------
# TECHNOLOGY DISTRIBUTION
# --------------------------------------------------

technology_counts = {}

for _, row in family_level.iterrows():

    technologies = row["technology_ids"]

    if not technologies:
        continue

    # One family contributes a total of 1,
    # split equally across its mapped technologies.

    contribution = 1 / len(technologies)

    for technology in technologies:

        technology_counts[technology] = (
            technology_counts.get(technology, 0)
            + contribution
        )

technology_distribution = pd.DataFrame([
    {
        "technology_id": technology,
        "fractional_family_count": round(count, 4)
    }
    for technology, count in sorted(technology_counts.items())
])


# --------------------------------------------------
# CPC ROOT COVERAGE DETAIL
# --------------------------------------------------

root_records = []

for root in sorted(all_observed_roots):

    families_with_root = family_level[
        family_level["cpc_groups"].apply(
            lambda values: root in values
        )
    ]

    technologies = sorted(mapping_lookup.get(root, set()))

    root_records.append({
        "cpc_root": root,
        "family_count": len(families_with_root),
        "is_mapped": bool(technologies),
        "technology_ids": technologies
    })

cpc_root_coverage = pd.DataFrame(root_records)


# --------------------------------------------------
# UNMAPPED CPC ROOTS
# --------------------------------------------------

unmapped_records = []

for _, row in family_level.iterrows():

    for root in row["unmapped_cpc_groups"]:

        unmapped_records.append({
            "family_id": row["family_id"],
            "cpc_group": root
        })

unmapped_df = pd.DataFrame(unmapped_records)

if not unmapped_df.empty:

    unmapped_summary = (
        unmapped_df
        .groupby("cpc_group")
        .agg(family_count=("family_id", "nunique"))
        .reset_index()
        .sort_values("family_count", ascending=False)
    )

else:

    unmapped_summary = pd.DataFrame(
        columns=["cpc_group", "family_count"]
    )


# --------------------------------------------------
# SAVE OUTPUTS
# --------------------------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

summary.to_csv(
    OUTPUT_DIR / "cpc_mapping_audit_summary.csv",
    index=False
)

family_level.to_csv(
    OUTPUT_DIR / "cpc_mapping_family_assignments.csv",
    index=False
)

unmapped_summary.to_csv(
    OUTPUT_DIR / "cpc_mapping_unmapped_groups.csv",
    index=False
)

technology_distribution.to_csv(
    OUTPUT_DIR / "cpc_mapping_technology_distribution.csv",
    index=False
)

cpc_root_coverage.to_csv(
    OUTPUT_DIR / "cpc_mapping_root_coverage.csv",
    index=False
)


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

print("\n========== CPC MAPPING AUDIT ==========")

print("\nFamily and CPC coverage summary:")
print(summary.to_string(index=False))

print("\nFamily mapping status:")
print(
    family_level["mapping_status"]
    .value_counts()
    .to_string()
)

print("\nTechnology distribution:")
print(technology_distribution.to_string(index=False))

print("\nTop unmapped CPC roots:")
print(unmapped_summary.head(20).to_string(index=False))

print("\nCPC root coverage detail:")
print(cpc_root_coverage.to_string(index=False))

print("\nOutput files saved in:", OUTPUT_DIR)
print("\nCPC mapping audit completed.")
