
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# CAGR scenarios
cagr_values = np.arange(-40, 65, 5)

df = pd.DataFrame({
    "cagr_pct": cagr_values
})

# Method 1: Linear clipping
df["linear_score"] = (
    50 + 2.5 * df["cagr_pct"]
).clip(0, 100)

# Method 2: Logistic transformation
k = 10

df["logistic_score"] = (
    100 / (1 + np.exp(-df["cagr_pct"] / k))
)

# Round scores
df[["linear_score", "logistic_score"]] = (
    df[["linear_score", "logistic_score"]].round(2)
)

# Display results
print("\nScoring method comparison:")
print(df.to_string(index=False))

# Save results
output_dir = Path("reports")
figure_dir = output_dir / "figures"

output_dir.mkdir(parents=True, exist_ok=True)
figure_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "growth_score_comparison.csv",
    index=False
)

# Plot both methods
plt.figure(figsize=(10, 6))

plt.plot(
    df["cagr_pct"],
    df["linear_score"],
    marker="o",
    label="Linear clipped score"
)

plt.plot(
    df["cagr_pct"],
    df["logistic_score"],
    marker="s",
    label="Logistic score"
)

plt.axhline(50, linestyle="--", label="Neutral score")
plt.axvline(0, linestyle="--")

plt.title("Comparison of Growth Scoring Methods")
plt.xlabel("CAGR (%)")
plt.ylabel("Growth Score (0–100)")

plt.legend()
plt.grid(alpha=0.25)
plt.tight_layout()

plt.savefig(
    figure_dir / "growth_score_comparison.png",
    dpi=300
)

plt.show()

print("\nGrowth scoring comparison completed.")
