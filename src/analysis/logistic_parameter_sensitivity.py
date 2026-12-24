
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# CAGR scenarios
cagr_values = np.arange(-40, 65, 5)

df = pd.DataFrame({
    "cagr_pct": cagr_values
})

# Test different scale parameters
for k in [5, 10, 20]:
    column = f"logistic_k_{k}"

    df[column] = (
        100 / (1 + np.exp(-df["cagr_pct"] / k))
    )

# Round values
df = df.round(2)

print("\nLogistic parameter sensitivity:")
print(df.to_string(index=False))

# Save results
output_dir = Path("reports")
figure_dir = output_dir / "figures"

output_dir.mkdir(parents=True, exist_ok=True)
figure_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "logistic_parameter_sensitivity.csv",
    index=False
)

# Plot
plt.figure(figsize=(10, 6))

for k in [5, 10, 20]:
    plt.plot(
        df["cagr_pct"],
        df[f"logistic_k_{k}"],
        marker="o",
        label=f"k = {k}"
    )

plt.axhline(50, linestyle="--", label="Neutral score")
plt.axvline(0, linestyle="--")

plt.title("Logistic Growth Score: Parameter Sensitivity")
plt.xlabel("CAGR (%)")
plt.ylabel("Growth Score (0–100)")

plt.legend()
plt.grid(alpha=0.25)
plt.tight_layout()

plt.savefig(
    figure_dir / "logistic_parameter_sensitivity.png",
    dpi=300
)

plt.show()

print("\nParameter sensitivity analysis completed.")
