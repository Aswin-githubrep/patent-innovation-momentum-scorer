
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

# 1. Paths
INPUT_FILE = Path("data/interim/pilot_patents_ai_classified.csv")

OUTPUT_DIR = Path("reports/figures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# 2. Load dataset
df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

# 3. Prepare publication year
df["publication_date"] = pd.to_datetime(
    df["publication_date"],
    errors="coerce"
)

df["publication_year"] = df["publication_date"].dt.year

# 4. Remove invalid years
df = df.dropna(subset=["publication_year"]).copy()

df["publication_year"] = df["publication_year"].astype(int)

# 5. Create year groups
historical_df = df[
    df["publication_year"].between(2000, 2025)
]

provisional_df = df[
    df["publication_year"] == 2026
]

# 6. Classification distribution by year
year_classification = pd.crosstab(
    historical_df["publication_year"],
    historical_df["ai_classification_oecd2025"]
)

print("AI classification by publication year:")
print(year_classification.to_string())

# 7. Save historical summary
year_classification.to_csv(
    REPORT_DIR / "ai_classification_by_year.csv"
)

# 8. Provisional classification summary
print("\n2026 provisional classification:")
print(
    provisional_df["ai_classification_oecd2025"]
    .value_counts()
    .to_string()
)

# 9. Plot stacked bar chart
year_classification.plot(
    kind="bar",
    stacked=True,
    figsize=(10, 6)
)

plt.title("AI Classification by Publication Year (Pilot Dataset)")
plt.xlabel("Publication Year")
plt.ylabel("Number of Publications")

plt.xticks(rotation=45)
plt.legend(title="Classification")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "ai_classification_by_year.png",
    dpi=300
)

plt.show()

print("\nAI classification year EDA completed.")
