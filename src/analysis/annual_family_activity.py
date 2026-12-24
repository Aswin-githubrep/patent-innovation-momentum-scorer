
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

# 1. Paths
INPUT_FILE = Path(
    "data/interim/historical_family_dataset_v2.csv"
)

OUTPUT_DIR = Path("reports/figures")
REPORT_DIR = Path("reports")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# 2. Load family-level data
df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

print("Historical families:", len(df))

# 3. Convert priority year
df["priority_year"] = pd.to_numeric(
    df["priority_year"],
    errors="coerce"
)

df = df.dropna(subset=["priority_year"]).copy()

df["priority_year"] = df["priority_year"].astype(int)

# 4. Group by priority year and classification
annual_summary = pd.crosstab(
    df["priority_year"],
    df["ai_classification_oecd2025"]
)

# Ensure all classification columns exist
for label in ["AI", "NOT_IDENTIFIED", "REVIEW"]:
    if label not in annual_summary.columns:
        annual_summary[label] = 0

annual_summary = annual_summary[
    ["AI", "NOT_IDENTIFIED", "REVIEW"]
]

# 5. Calculate totals and AI share
annual_summary["total_families"] = (
    annual_summary.sum(axis=1)
)

annual_summary["ai_share_pct"] = (
    annual_summary["AI"]
    / annual_summary["total_families"]
    * 100
).round(2)

annual_summary.index.name = "priority_year"

print("\nAnnual family activity:")
print(annual_summary.to_string())

# 6. Save annual summary
annual_summary.to_csv(
    REPORT_DIR / "annual_family_activity.csv"
)

# 7. Plot annual family counts
annual_summary[
    ["AI", "NOT_IDENTIFIED", "REVIEW"]
].plot(
    kind="bar",
    stacked=True,
    figsize=(11, 6)
)

plt.title("Annual Patent Family Activity by AI Classification")
plt.xlabel("Earliest Priority Year")
plt.ylabel("Number of Patent Families")
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "annual_family_activity.png",
    dpi=300
)

plt.show()

# 8. Plot AI share
plt.figure(figsize=(10, 5))

plt.bar(
    annual_summary.index.astype(str),
    annual_summary["ai_share_pct"]
)

plt.title("AI-Identified Share of Patent Families by Priority Year")
plt.xlabel("Earliest Priority Year")
plt.ylabel("AI-Identified Families (%)")
plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "annual_ai_family_share.png",
    dpi=300
)

plt.show()

print("\nAnnual family activity analysis completed.")
