
import pandas as pd
import numpy as np
from pathlib import Path

# Synthetic data for demonstration
data = {
    "family_id": [
        "F001", "F002", "F003", "F004", "F005",
        "F006", "F007", "F008", "F009", "F010",
        "F011", "F012"
    ],
    "technology": [
        "Computer Vision", "Computer Vision",
        "Computer Vision", "NLP", "NLP", "NLP",
        "Robotics AI", "Robotics AI",
        "Speech AI", "Speech AI",
        "Speech AI", "Computer Vision"
    ],
    "publication_year": [
        2018, 2018, 2018, 2018, 2018, 2018,
        2018, 2018, 2018, 2018, 2018, 2019
    ],
    "forward_citations_5yr": [
        4, 12, 8, 3, 6, 25,
        2, 15, 1, 5, 9, 10
    ]
}

df = pd.DataFrame(data)

# Calculate mean citations within each
# technology and publication-year cohort
df["cohort_mean_citations"] = (
    df.groupby(
        ["technology", "publication_year"]
    )["forward_citations_5yr"]
    .transform("mean")
)

# Normalised citation impact
df["normalised_citation_impact"] = (
    df["forward_citations_5yr"]
    / df["cohort_mean_citations"]
)

# Log transformation
df["log_normalised_impact"] = np.log1p(
    df["normalised_citation_impact"]
)

# Display results
print("\nNormalised citation impact:")
print(
    df.round(3).to_string(index=False)
)

# Technology-level summary
summary = (
    df.groupby("technology")
    .agg(
        family_count=("family_id", "count"),
        mean_normalised_impact=(
            "normalised_citation_impact", "mean"
        ),
        median_normalised_impact=(
            "normalised_citation_impact", "median"
        )
    )
    .reset_index()
)

print("\nTechnology-level normalised impact:")
print(summary.round(3).to_string(index=False))

# Save outputs
output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "citation_normalisation.csv",
    index=False
)

summary.to_csv(
    output_dir / "citation_normalisation_summary.csv",
    index=False
)

print("\nCitation normalisation sandbox completed.")
