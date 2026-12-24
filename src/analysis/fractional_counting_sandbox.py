
import pandas as pd
from collections import defaultdict
from pathlib import Path

# Synthetic patent family assignments
families = [
    {"family_id": "F001", "categories": ["Computer Vision"]},
    {"family_id": "F002", "categories": ["NLP"]},
    {"family_id": "F003", "categories": ["Computer Vision", "Robotics AI"]},
    {"family_id": "F004", "categories": ["Robotics AI", "Autonomous Systems"]},
    {"family_id": "F005", "categories": ["Speech AI"]},
]

fractional_counts = defaultdict(float)
ordinary_counts = defaultdict(int)

for family in families:

    categories = family["categories"]

    if not categories:
        continue

    # Ordinary counting
    for category in categories:
        ordinary_counts[category] += 1

    # Fractional counting
    weight = 1 / len(categories)

    for category in categories:
        fractional_counts[category] += weight


# Convert into DataFrames
ordinary_df = pd.DataFrame(
    ordinary_counts.items(),
    columns=["technology", "ordinary_count"]
)

fractional_df = pd.DataFrame(
    fractional_counts.items(),
    columns=["technology", "fractional_count"]
)

results = ordinary_df.merge(
    fractional_df,
    on="technology",
    how="outer"
).fillna(0)

results = results.sort_values("technology")

print("\nTechnology counting comparison:")
print(results.round(2).to_string(index=False))

print("\n--- TOTALS ---")
print("Unique patent families:", len(families))
print("Ordinary category assignments:", results["ordinary_count"].sum())
print("Fractional family contributions:", round(results["fractional_count"].sum(), 2))

# Save results
output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

results.to_csv(
    output_dir / "fractional_counting_sandbox.csv",
    index=False
)

print("\nFractional counting sandbox completed.")
