
from pathlib import Path

import pandas as pd

# 1. Load historical family dataset
INPUT_FILE = Path(
    "data/interim/historical_family_dataset_v2.csv"
)

OUTPUT_DIR = Path("reports")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

# 2. Prepare priority year
df["priority_year"] = pd.to_numeric(
    df["priority_year"],
    errors="coerce"
)

df = df.dropna(subset=["priority_year"]).copy()

df["priority_year"] = df["priority_year"].astype(int)

# 3. Annual family counts
annual_counts = (
    df.groupby("priority_year")
    .size()
    .reset_index(name="total_families")
    .sort_values("priority_year")
)

# 4. Identify gaps between observed years
annual_counts["previous_observed_year"] = (
    annual_counts["priority_year"].shift(1)
)

annual_counts["years_since_previous_observation"] = (
    annual_counts["priority_year"]
    - annual_counts["previous_observed_year"]
)

annual_counts["consecutive_year"] = (
    annual_counts["years_since_previous_observation"] == 1
)

# 5. Display results
print("\nAnnual family observations:")
print(annual_counts.to_string(index=False))

# 6. Coverage assessment
observed_years = annual_counts["priority_year"].tolist()

total_observed_years = len(observed_years)

consecutive_pairs = annual_counts[
    annual_counts["consecutive_year"]
]

print("\n--- GROWTH READINESS AUDIT ---")

print("Historical families:", len(df))
print("Distinct observed years:", total_observed_years)

print(
    "Consecutive year-to-year pairs:",
    len(consecutive_pairs)
)

print(
    "Observed years:",
    observed_years
)

# 7. Save audit
annual_counts.to_csv(
    OUTPUT_DIR / "growth_readiness_audit.csv",
    index=False
)

print("\nSaved: reports/growth_readiness_audit.csv")

print("\nGrowth readiness audit completed.")
