
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Illustrative CAGR scenarios
data = {
    "cagr_pct": [-40, -20, -10, 0, 5, 10, 15, 20, 25, 30, 40, 60]
}

df = pd.DataFrame(data)

# Current scoring formula
df["growth_score"] = (
    50 + 2.5 * df["cagr_pct"]
).clip(0, 100)

df["growth_score"] = df["growth_score"].round(2)

print("\nGrowth score sensitivity:")
print(df.to_string(index=False))

# Save results
output_dir = Path("reports")
figure_dir = output_dir / "figures"

output_dir.mkdir(parents=True, exist_ok=True)
figure_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "growth_score_sensitivity.csv",
    index=False
)

# Plot scoring behaviour
plt.figure(figsize=(9, 5))

plt.plot(
    df["cagr_pct"],
    df["growth_score"],
    marker="o"
)

plt.axhline(50, linestyle="--", label="Neutral score")
plt.axvline(0, linestyle="--")

plt.title("Growth Score Sensitivity Analysis")
plt.xlabel("CAGR (%)")
plt.ylabel("Growth Score (0–100)")

plt.xlim(-40, 60)
plt.ylim(0, 105)

plt.legend()
plt.tight_layout()

plt.savefig(
    figure_dir / "growth_score_sensitivity.png",
    dpi=300
)

plt.show()

print("\nSensitivity analysis completed.")
