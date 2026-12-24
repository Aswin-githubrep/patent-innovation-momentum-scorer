import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Paths and approved technology categories
# --------------------------------------------------

ASSIGNMENT_FILE = Path(
    "data/interim/technology_family_assignments_v2.csv"
)

HISTORICAL_FILE = Path(
    "data/interim/historical_family_dataset_v2.csv"
)

PROVISIONAL_FILE = Path(
    "data/interim/provisional_2026_family_dataset_v2.csv"
)

REPORT_DIR = Path("reports")
FIGURE_DIR = REPORT_DIR / "figures"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

TECHNOLOGIES = {
    "T1": "Machine Learning & AI Algorithms",
    "T2": "Computer Vision",
    "T3": "Natural Language Processing",
    "T4": "Speech & Audio Intelligence",
    "T5": "Robotics & Autonomous Systems",
    "T6": "AI Applications & Hardware"
}


# --------------------------------------------------
# 2. Helper functions
# --------------------------------------------------

def load_csv(path):
    if not path.exists():
        raise FileNotFoundError(
            f"Required input file not found: {path}"
        )

    return pd.read_csv(
        path,
        dtype="string",
        keep_default_na=False
    )


def parse_json_list(value):
    """Convert a JSON-list string into a Python list."""

    if not value or pd.isna(value):
        return []

    parsed = json.loads(value)

    if not isinstance(parsed, list):
        raise ValueError(
            f"Expected a JSON list, received: {value}"
        )

    return parsed


def calculate_diversification(counts):
    """
    Calculate HHI, Shannon entropy and normalised entropy.

    All six approved technology categories are included,
    including categories with zero assigned families.
    """

    counts = np.asarray(counts, dtype=float)

    total = counts.sum()

    if total <= 0:
        return None, None, None

    proportions = counts / total

    # Herfindahl-Hirschman Index
    hhi = np.sum(proportions ** 2)

    # Shannon entropy
    nonzero = proportions[proportions > 0]

    entropy = -np.sum(
        nonzero * np.log(nonzero)
    )

    # Normalise against the six-category taxonomy
    number_of_categories = len(TECHNOLOGIES)

    normalised_entropy = (
        entropy / np.log(number_of_categories)
    )

    return hhi, entropy, normalised_entropy


# --------------------------------------------------
# 3. Load v2 datasets
# --------------------------------------------------

assignments = load_csv(ASSIGNMENT_FILE)
historical = load_csv(HISTORICAL_FILE)
provisional = load_csv(PROVISIONAL_FILE)

required_assignment_columns = {
    "family_id",
    "technology_ids",
    "technology_mapping_status",
    "fractional_contribution_per_technology"
}

required_family_columns = {
    "family_id",
    "ai_classification_oecd2025"
}

if not required_assignment_columns.issubset(assignments.columns):
    raise ValueError(
        "Technology assignment file is missing required columns."
    )

for name, dataset in [
    ("Historical", historical),
    ("Provisional", provisional)
]:
    if not required_family_columns.issubset(dataset.columns):
        raise ValueError(
            f"{name} family dataset is missing required columns."
        )


# --------------------------------------------------
# 4. Normalise and validate family identifiers
# --------------------------------------------------

for dataset in [assignments, historical, provisional]:

    dataset["family_id"] = (
        dataset["family_id"].astype("string").str.strip()
    )

    if dataset["family_id"].duplicated().any():
        raise ValueError(
            "Duplicate family IDs found in an input dataset."
        )


# Keep only OECD AI-identified families in the two cohorts
historical_ai = historical[
    historical["ai_classification_oecd2025"].str.strip() == "AI"
].copy()

provisional_ai = provisional[
    provisional["ai_classification_oecd2025"].str.strip() == "AI"
].copy()

# The two cohorts must not overlap
overlap = (
    set(historical_ai["family_id"])
    & set(provisional_ai["family_id"])
)

if overlap:
    raise ValueError(
        f"Families appear in both cohorts: {sorted(overlap)}"
    )


# --------------------------------------------------
# 5. Prepare technology assignments
# --------------------------------------------------

assignments["technology_list"] = (
    assignments["technology_ids"].apply(parse_json_list)
)

assignments["fractional_contribution_per_technology"] = (
    pd.to_numeric(
        assignments["fractional_contribution_per_technology"],
        errors="coerce"
    )
)

if assignments[
    "fractional_contribution_per_technology"
].isna().any():
    raise ValueError(
        "Invalid fractional contribution values found."
    )

valid_statuses = {
    "ASSIGNED",
    "ASSIGNED_WITH_REVIEW",
    "REVIEW"
}

unexpected_statuses = (
    set(assignments["technology_mapping_status"])
    - valid_statuses
)

if unexpected_statuses:
    raise ValueError(
        f"Unexpected mapping statuses: {unexpected_statuses}"
    )

for _, row in assignments.iterrows():

    technologies = row["technology_list"]
    contribution = row[
        "fractional_contribution_per_technology"
    ]

    if not technologies:
        if not np.isclose(contribution, 0.0):
            raise ValueError(
                f"Unassigned family {row['family_id']} "
                "has a nonzero contribution."
            )
        continue

    if not set(technologies).issubset(TECHNOLOGIES):
        raise ValueError(
            f"Unknown technology ID for family {row['family_id']}."
        )

    expected_contribution = 1 / len(technologies)

    if not np.isclose(
        contribution,
        expected_contribution
    ):
        raise ValueError(
            f"Fractional contribution mismatch for "
            f"family {row['family_id']}."
        )


# --------------------------------------------------
# 6. Match assignments to each AI cohort
# --------------------------------------------------

cohorts = {
    "Historical": historical_ai,
    "Provisional_2026": provisional_ai
}

distribution_results = []
summary_results = []
coverage_results = []

for cohort_name, cohort_df in cohorts.items():

    cohort_assignments = cohort_df[
        ["family_id"]
    ].merge(
        assignments,
        on="family_id",
        how="left",
        validate="one_to_one",
        indicator=True
    )

    unmatched = cohort_assignments[
        cohort_assignments["_merge"] != "both"
    ]

    if not unmatched.empty:
        raise ValueError(
            f"{len(unmatched)} AI families in {cohort_name} "
            "have no technology assignment record."
        )

    cohort_assignments = cohort_assignments.drop(
        columns=["_merge"]
    )

    assigned_mask = cohort_assignments[
        "technology_list"
    ].apply(bool)

    assigned = cohort_assignments[assigned_mask]

    review_only = cohort_assignments[
        ~assigned_mask
    ]

    # Aggregate fractional contributions by category
    category_counts = {
        technology_id: 0.0
        for technology_id in TECHNOLOGIES
    }

    for _, row in assigned.iterrows():

        contribution = row[
            "fractional_contribution_per_technology"
        ]

        for technology_id in row["technology_list"]:
            category_counts[technology_id] += contribution

    total_fractional_families = sum(
        category_counts.values()
    )

    # Each assigned family must contribute exactly one
    if not np.isclose(
        total_fractional_families,
        len(assigned)
    ):
        raise ValueError(
            f"Fractional count reconciliation failed for "
            f"{cohort_name}."
        )

    counts = [
        category_counts[technology_id]
        for technology_id in TECHNOLOGIES
    ]

    hhi, entropy, normalised_entropy = (
        calculate_diversification(counts)
    )

    # Category-level results
    for technology_id, technology_name in TECHNOLOGIES.items():

        distribution_results.append({
            "cohort": cohort_name,
            "technology_id": technology_id,
            "technology": technology_name,
            "fractional_family_count": round(
                category_counts[technology_id], 4
            )
        })

    # Diversification metrics
    summary_results.append({
        "cohort": cohort_name,
        "assigned_families": len(assigned),
        "review_only_families": len(review_only),
        "total_ai_families": len(cohort_assignments),
        "total_fractional_family_count": round(
            total_fractional_families, 4
        ),
        "HHI": round(hhi, 4) if hhi is not None else None,
        "shannon_entropy": (
            round(entropy, 4) if entropy is not None else None
        ),
        "normalised_entropy": (
            round(normalised_entropy, 4)
            if normalised_entropy is not None else None
        )
    })

    # Mapping coverage audit
    status_counts = (
        cohort_assignments["technology_mapping_status"]
        .value_counts()
        .to_dict()
    )

    coverage_results.append({
        "cohort": cohort_name,
        "total_ai_families": len(cohort_assignments),
        "assigned": status_counts.get("ASSIGNED", 0),
        "assigned_with_review": status_counts.get(
            "ASSIGNED_WITH_REVIEW", 0
        ),
        "review_only": status_counts.get("REVIEW", 0),
        "families_with_any_assignment": len(assigned),
        "families_without_assignment": len(review_only)
    })


# --------------------------------------------------
# 7. Create result DataFrames
# --------------------------------------------------

distribution_df = pd.DataFrame(distribution_results)
summary_df = pd.DataFrame(summary_results)
coverage_df = pd.DataFrame(coverage_results)


# --------------------------------------------------
# 8. Display results
# --------------------------------------------------

print("\n--- TECHNOLOGY DISTRIBUTION ---")
print(
    distribution_df.to_string(index=False)
)

print("\n--- DIVERSIFICATION METRICS ---")
print(
    summary_df.round(4).to_string(index=False)
)

print("\n--- MAPPING COVERAGE AUDIT ---")
print(
    coverage_df.to_string(index=False)
)


# --------------------------------------------------
# 9. Save results
# --------------------------------------------------

distribution_df.to_csv(
    REPORT_DIR / "actual_technology_distribution_v2.csv",
    index=False
)

summary_df.to_csv(
    REPORT_DIR / "actual_diversification_metrics_v2.csv",
    index=False
)

coverage_df.to_csv(
    REPORT_DIR / "actual_diversification_coverage_v2.csv",
    index=False
)

print("\nSaved:")
print("reports/actual_technology_distribution_v2.csv")
print("reports/actual_diversification_metrics_v2.csv")
print("reports/actual_diversification_coverage_v2.csv")


# --------------------------------------------------
# 10. Visualise technology distribution
# --------------------------------------------------

plot_df = distribution_df.pivot(
    index="technology",
    columns="cohort",
    values="fractional_family_count"
)

plot_df = plot_df.reindex(
    list(TECHNOLOGIES.values())
)

plot_df.plot(
    kind="bar",
    figsize=(11, 6)
)

plt.title("AI Patent Family Technology Distribution")
plt.xlabel("Technology Category")
plt.ylabel("Fractional Patent Families")
plt.xticks(rotation=35, ha="right")
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "actual_technology_distribution_v2.png",
    dpi=300
)

plt.show()

print("\nDiversification analysis completed.")