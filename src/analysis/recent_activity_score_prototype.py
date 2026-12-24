
import numpy as np
import pandas as pd
from pathlib import Path

# Synthetic annual averages for two periods
data = {
    "technology": [
        "Computer Vision",
        "Robotics AI",
        "NLP",
        "Speech AI",
        "Autonomous Systems"
    ],
    "previous_3yr_average": [1000, 100, 250, 150, 400],
    "recent_3yr_average": [1500, 230, 600, 100, 1000]
}

df = pd.DataFrame(data)

# Calculate recent activity ratio
df["recent_activity_ratio"] = (
    df["recent_3yr_average"]
    / df["previous_3yr_average"]
)

# Calculate percentage change
df["activity_change_pct"] = (
    (df["recent_activity_ratio"] - 1) * 100
)

# Logistic transformation
k = 0.5

df["recent_activity_score"] = (
    100 / (
        1 + np.exp(
            -np.log(df["recent_activity_ratio"]) / k
        )
    )
)

# Round values
df[
    [
        "recent_activity_ratio",
        "activity_change_pct",
        "recent_activity_score"
    ]
] = df[
    [
        "recent_activity_ratio",
        "activity_change_pct",
        "recent_activity_score"
    ]
].round(2)

# Rank technologies
df = df.sort_values(
    "recent_activity_score",
    ascending=False
)

print("\nRecent Activity Score Prototype:")
print(df.to_string(index=False))

# Save results
output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "recent_activity_score_prototype.csv",
    index=False
)

print("\nRecent activity score prototype completed.")
