
import pandas as pd
from pathlib import Path

# Illustrative technology data
data = {
    "technology": [
        "Computer Vision",
        "Robotics AI",
        "NLP",
        "Speech AI",
        "Autonomous Systems"
    ],
    "families_2020": [1000, 100, 250, 150, 400],
    "families_2025": [1500, 230, 600, 300, 1000]
}

df = pd.DataFrame(data)

# Calculate five-year CAGR
df["cagr_pct"] = (
    (df["families_2025"] / df["families_2020"])
    ** (1 / 5) - 1
) * 100

# Experimental 0-100 growth score
df["growth_score"] = (
    50 + 2.5 * df["cagr_pct"]
).clip(0, 100)

df["growth_score"] = df["growth_score"].round(2)
df["cagr_pct"] = df["cagr_pct"].round(2)

# Display ranking
df = df.sort_values(
    "growth_score",
    ascending=False
)

print("\nTechnology Growth Score Prototype:")
print(df.to_string(index=False))

# Save results
output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "growth_score_prototype.csv",
    index=False
)

print("\nGrowth score prototype completed.")
