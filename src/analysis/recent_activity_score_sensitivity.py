
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Illustrative activity ratios
ratios = np.array([
    0.25, 0.5, 0.67, 0.8, 0.9,
    1.0, 1.1, 1.25, 1.5, 2.0, 3.0, 4.0
])

df = pd.DataFrame({
    "recent_activity_ratio": ratios
})

# Test different sensitivity parameters
for k in [0.25, 0.5, 1.0]:
    df[f"score_k_{k}"] = (
        100 / (
            1 + np.exp(
                -np.log(df["recent_activity_ratio"]) / k
            )
        )
    )

# Round scores
df = df.round(2)

print("\nRecent activity score sensitivity:")
print(df.to_string(index=False))

# Save results
output_dir = Path("reports")
figure_dir = output_dir / "figures"

output_dir.mkdir(parents=True, exist_ok=True)
figure_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "recent_activity_score_sensitivity.csv",
    index=False
)

# Visualisation
plt.figure(figsize=(10, 6))

for k in [0.25, 0.5, 1.0]:
    plt.plot(
        df["recent_activity_ratio"],
        df[f"score_k_{k}"],
        marker="o",
        label=f"k = {k}"
    )

plt.axhline(50, linestyle="--", label="Neutral score")
plt.axvline(1, linestyle="--")

plt.xscale("log")
plt.title("Recent Activity Score Sensitivity")
plt.xlabel("Recent Activity Ratio (log scale)")
plt.ylabel("Recent Activity Score (0–100)")

plt.legend()
plt.grid(alpha=0.25)
plt.tight_layout()

plt.savefig(
    figure_dir / "recent_activity_score_sensitivity.png",
    dpi=300
)

plt.show()

print("\nRecent activity sensitivity analysis completed.")
