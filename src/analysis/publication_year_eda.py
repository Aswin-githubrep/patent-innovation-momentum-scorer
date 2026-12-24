
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

# --------------------------------------------------
# 1. File paths
# --------------------------------------------------

INPUT_FILE = Path(
    "data/interim/pilot_patents_ai_classified.csv"
)

OUTPUT_DIR = Path("reports/figures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# 2. Load dataset
# --------------------------------------------------

df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

print("Dataset shape:", df.shape)

# --------------------------------------------------
# 3. Convert publication date
# --------------------------------------------------

df["publication_date"] = pd.to_datetime(
    df["publication_date"],
    errors="coerce"
)

# Extract publication year
df["publication_year"] = (
    df["publication_date"].dt.year
)

# --------------------------------------------------
# 4. Check missing and invalid dates
# --------------------------------------------------

missing_dates = df["publication_date"].isna().sum()

print("\nMissing or invalid publication dates:", missing_dates)

# Exclude invalid dates from year analysis
valid_df = df.dropna(subset=["publication_year"]).copy()

# --------------------------------------------------
# 5. Separate historical and provisional records
# --------------------------------------------------

historical_df = valid_df[
    valid_df["publication_year"].between(2000, 2025)
]

provisional_df = valid_df[
    valid_df["publication_year"] == 2026
]

# --------------------------------------------------
# 6. Calculate yearly publication counts
# --------------------------------------------------

yearly_counts = (
    historical_df.groupby("publication_year")
    .size()
    .reset_index(name="publication_count")
    .sort_values("publication_year")
)

print("\nHistorical publication counts:")
print(yearly_counts.to_string(index=False))

print("\n2026 provisional records:", len(provisional_df))

# --------------------------------------------------
# 7. Save summary
# --------------------------------------------------

yearly_counts.to_csv(
    "reports/publication_year_summary.csv",
    index=False
)

# --------------------------------------------------
# 8. Plot historical distribution
# --------------------------------------------------

plt.figure(figsize=(10, 5))

plt.bar(
    yearly_counts["publication_year"].astype(str),
    yearly_counts["publication_count"]
)

plt.title("Patent Publications by Year (Pilot Dataset)")
plt.xlabel("Publication Year")
plt.ylabel("Number of Publications")

plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "publication_year_distribution.png",
    dpi=300
)

plt.show()

print("\nEDA completed successfully.")
