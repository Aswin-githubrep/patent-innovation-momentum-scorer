
import json
from pathlib import Path
from collections import Counter

import pandas as pd
import matplotlib.pyplot as plt

# 1. Paths
INPUT_FILE = Path("data/interim/pilot_patents_ai_classified.csv")
OUTPUT_DIR = Path("reports/figures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# 2. Load data
df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

# 3. Parse list columns
def parse_list(value):
    if not value:
        return []

    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (json.JSONDecodeError, TypeError):
        return []

# 4. Count all CPC groups

all_cpc = Counter()

for value in df["cpc_codes"]:
    codes = parse_list(value)

    # set() prevents counting the same group
    # multiple times within one patent
    unique_groups = {
        str(code).split("/")[0].replace(" ", "").strip()
        for code in codes
        if str(code).strip()
    }

    all_cpc.update(unique_groups)


# 5. Top 15 CPC groups across all records

cpc_summary = pd.DataFrame(
    all_cpc.most_common(15),
    columns=["cpc_group", "record_count"]
)

print("\nTop 15 CPC groups across all records:")
print(cpc_summary.to_string(index=False))


# 6. Count unique CPC groups among AI records

ai_df = df[
    df["ai_classification_oecd2025"] == "AI"
]

ai_cpc = Counter()

for value in ai_df["cpc_codes"]:
    codes = parse_list(value)

    unique_groups = {
        str(code).split("/")[0].replace(" ", "").strip()
        for code in codes
        if str(code).strip()
    }

    ai_cpc.update(unique_groups)


ai_summary = pd.DataFrame(
    ai_cpc.most_common(15),
    columns=["cpc_group", "record_count"]
)

print("\nTop 15 CPC groups among AI records:")
print(ai_summary.to_string(index=False))

# 7. Save summaries
cpc_summary.to_csv(
    REPORT_DIR / "top_cpc_groups_all.csv",
    index=False
)

ai_summary.to_csv(
    REPORT_DIR / "top_cpc_groups_ai.csv",
    index=False
)

# 8. Plot overall CPC distribution
if not cpc_summary.empty:
    plot_df = cpc_summary.sort_values("record_count")

    plt.figure(figsize=(10, 6))
    plt.barh(
        plot_df["cpc_group"],
        plot_df["record_count"]
    )

    plt.title("Top CPC Groups Across Pilot Dataset")
    plt.xlabel("Number of Records")
    plt.ylabel("CPC Group")

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "top_cpc_groups_all.png",
        dpi=300
    )

    plt.show()

# 9. Plot AI CPC distribution
if not ai_summary.empty:
    plot_df = ai_summary.sort_values("record_count")

    plt.figure(figsize=(10, 6))
    plt.barh(
        plot_df["cpc_group"],
        plot_df["record_count"]
    )

    plt.title("Top CPC Groups Among AI-Identified Records")
    plt.xlabel("Number of Records")
    plt.ylabel("CPC Group")

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "top_cpc_groups_ai.png",
        dpi=300
    )

    plt.show()

print("\nCPC distribution EDA completed.")