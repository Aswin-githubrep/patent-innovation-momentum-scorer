
import pandas as pd
import numpy as np
from pathlib import Path

# Synthetic patent-family citation data
data = {
    "family_id": [
        "F001", "F002", "F003", "F004", "F005",
        "F006", "F007", "F008", "F009", "F010"
    ],
    "technology": [
        "Computer Vision", "Computer Vision",
        "Computer Vision", "NLP", "NLP",
        "NLP", "Robotics AI", "Robotics AI",
        "Speech AI", "Speech AI"
    ],
    "publication_year": [
        2018, 2018, 2019, 2018, 2019,
        2020, 2018, 2020, 2019, 2020
    ],
    "forward_citations_5yr": [
        4, 12, 8, 3, 6,
        25, 2, 15, 1, 5
    ]
}

df = pd.DataFrame(data)

# Calculate overall citation statistics
overall_mean = df["forward_citations_5yr"].mean()
overall_median = df["forward_citations_5yr"].median()

print("\nOverall citation statistics:")
print("Mean citations:", round(overall_mean, 2))
print("Median citations:", round(overall_median, 2))

# Technology-level statistics
technology_stats = (
    df.groupby("technology")["forward_citations_5yr"]
    .agg(
        family_count="count",
        mean_citations="mean",
        median_citations="median",
        total_citations="sum"
    )
    .reset_index()
)

technology_stats = technology_stats.round(2)

print("\nTechnology-level citation statistics:")
print(technology_stats.to_string(index=False))

# Log transformation to reduce skew
df["log_citation_impact"] = np.log1p(
    df["forward_citations_5yr"]
)

print("\nCitation data with log transformation:")
print(
    df[
        [
            "family_id",
            "forward_citations_5yr",
            "log_citation_impact"
        ]
    ].round(3).to_string(index=False)
)

# Save outputs
output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "citation_impact_sandbox.csv",
    index=False
)

technology_stats.to_csv(
    output_dir / "technology_citation_statistics.csv",
    index=False
)

print("\nCitation impact sandbox completed.")
