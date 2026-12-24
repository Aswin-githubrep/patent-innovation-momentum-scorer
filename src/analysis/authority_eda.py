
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

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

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
# 3. Prepare publication year
# --------------------------------------------------

df["publication_date"] = pd.to_datetime(
    df["publication_date"],
    errors="coerce"
)

df["publication_year"] = (
    df["publication_date"].dt.year
)

# --------------------------------------------------
# 4. Separate historical and provisional records
# --------------------------------------------------

historical_df = df[
    df["publication_year"].between(2000, 2025)
].copy()

provisional_df = df[
    df["publication_year"] == 2026
].copy()

print("\nHistorical records:", len(historical_df))
print("2026 provisional records:", len(provisional_df))

# --------------------------------------------------
# 5. Overall authority distribution
# --------------------------------------------------

authority_counts = (
    df["country_code"]
    .replace("", pd.NA)
    .value_counts()
    .rename_axis("authority_code")
    .reset_index(name="publication_count")
)

print("\nOverall authority distribution:")
print(authority_counts.to_string(index=False))

# --------------------------------------------------
# 6. Compare historical and provisional records
# --------------------------------------------------

historical_counts = (
    historical_df["country_code"]
    .value_counts()
    .rename("historical_count")
)

provisional_counts = (
    provisional_df["country_code"]
    .value_counts()
    .rename("provisional_count")
)

comparison = pd.concat(
    [historical_counts, provisional_counts],
    axis=1
).fillna(0).astype(int)

comparison.index.name = "authority_code"

comparison = comparison.reset_index()

print("\nHistorical vs provisional:")
print(comparison.to_string(index=False))

# --------------------------------------------------
# 7. Save reports
# --------------------------------------------------

authority_counts.to_csv(
    REPORT_DIR / "authority_distribution.csv",
    index=False
)

comparison.to_csv(
    REPORT_DIR / "authority_historical_vs_provisional.csv",
    index=False
)

# --------------------------------------------------
# 8. Visualise authority distribution
# --------------------------------------------------

plot_df = authority_counts.sort_values(
    "publication_count",
    ascending=True
)

plt.figure(figsize=(9, 6))

plt.barh(
    plot_df["authority_code"],
    plot_df["publication_count"]
)

plt.title("Patent Publications by Authority (Pilot Dataset)")
plt.xlabel("Number of Publications")
plt.ylabel("Patent Authority")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "authority_distribution.png",
    dpi=300
)

plt.show()

print("\nAuthority EDA completed successfully.")
