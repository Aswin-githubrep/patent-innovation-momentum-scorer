
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

# 1. Paths
INPUT_FILE = Path("data/interim/pilot_patents_ai_classified.csv")
OUTPUT_DIR = Path("reports/figures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 2. Load data
df = pd.read_csv(INPUT_FILE, dtype="string", keep_default_na=False)

# 3. Convert priority date
df["earliest_priority_date"] = pd.to_datetime(
    df["earliest_priority_date"],
    errors="coerce"
)

# 4. Extract priority year
df["priority_year"] = df["earliest_priority_date"].dt.year

# 5. Check missing values
print("Total records:", len(df))
print("Missing priority dates:", df["priority_year"].isna().sum())

# 6. Historical and provisional data
# Identify provisional records using publication year
df["publication_date"] = pd.to_datetime(
    df["publication_date"],
    errors="coerce"
)

df["publication_year"] = df["publication_date"].dt.year

historical_df = df[
    df["publication_year"].between(2000, 2025)
    & df["priority_year"].between(2000, 2025)
]

provisional_df = df[
    df["publication_year"] == 2026
]

print("\nHistorical records:", len(historical_df))
print("2026 provisional publications:", len(provisional_df))

print("\nPriority years of provisional publications:")
print(
    provisional_df["priority_year"]
    .value_counts()
    .sort_index()
)

# 7. Count patents by priority year
yearly_counts = (
    historical_df.groupby("priority_year")
    .size()
    .reset_index(name="patent_count")
    .sort_values("priority_year")
)

print("\nPriority-year distribution:")
print(yearly_counts.to_string(index=False))

print("\n2026 provisional records:", len(provisional_df))

# 8. Save summary
yearly_counts.to_csv(
    "reports/priority_year_summary.csv",
    index=False
)

# 9. Plot
plt.figure(figsize=(10, 5))

plt.bar(
    yearly_counts["priority_year"].astype(int).astype(str),
    yearly_counts["patent_count"]
)

plt.title("Patent Families by Priority Year (Pilot Dataset)")
plt.xlabel("Priority Year")
plt.ylabel("Number of Records")

plt.xticks(rotation=45)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "priority_year_distribution.png",
    dpi=300
)

plt.show()

print("\nPriority-year EDA completed.")
