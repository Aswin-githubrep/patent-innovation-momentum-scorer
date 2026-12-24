
import numpy as np
import pandas as pd
from pathlib import Path

# Synthetic distributions
data = {
    "technology": [
        "Computer Vision",
        "NLP",
        "Robotics AI",
        "Speech AI",
        "Autonomous Systems"
    ],
    "concentrated": [90, 5, 2, 2, 1],
    "moderately_diverse": [40, 25, 15, 12, 8],
    "equally_diverse": [20, 20, 20, 20, 20]
}

df = pd.DataFrame(data)

def calculate_diversification_score(counts):

    counts = np.asarray(counts, dtype=float)

    if np.any(counts < 0):
        raise ValueError("Counts cannot be negative.")

    total = counts.sum()

    if total <= 0:
        return np.nan, np.nan, np.nan

    proportions = counts / total

    # HHI
    hhi = np.sum(proportions ** 2)

    # Shannon entropy
    nonzero = proportions[proportions > 0]

    entropy = -np.sum(
        nonzero * np.log(nonzero)
    )

    # Normalised entropy
    n = len(counts)

    if n > 1:
        normalised_entropy = entropy / np.log(n)
    else:
        normalised_entropy = 0.0

    diversification_score = (
        normalised_entropy * 100
    )

    return (
        hhi,
        entropy,
        diversification_score
    )


results = []

for distribution in [
    "concentrated",
    "moderately_diverse",
    "equally_diverse"
]:

    hhi, entropy, score = calculate_diversification_score(
        df[distribution]
    )

    results.append({
        "distribution": distribution,
        "total_families": df[distribution].sum(),
        "HHI": hhi,
        "entropy": entropy,
        "diversification_score": score
    })


results_df = pd.DataFrame(results)

print("\nDiversification score comparison:")
print(results_df.round(4).to_string(index=False))

# Save results
output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

results_df.to_csv(
    output_dir / "diversification_score_prototype.csv",
    index=False
)

print("\nDiversification score prototype completed.")
