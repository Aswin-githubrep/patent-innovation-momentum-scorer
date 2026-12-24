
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

# 2. Load dataset
df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

# 3. Keep AI-identified records
ai_df = df[
    df["ai_classification_oecd2025"] == "AI"
].copy()

print("AI-identified publications:", len(ai_df))

# 4. Parse keyword list
def parse_list(value):
    if not value:
        return []

    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except (json.JSONDecodeError, TypeError):
        return []

# 5. Count unique publications per keyword
keyword_counts = Counter()

for value in ai_df["matched_ai_keywords"]:
    keywords = {
        str(keyword).strip().lower()
        for keyword in parse_list(value)
        if str(keyword).strip()
    }

    keyword_counts.update(keywords)

# 6. Create summary
keyword_summary = pd.DataFrame(
    keyword_counts.most_common(20),
    columns=["ai_keyword", "publication_count"]
)

print("\nTop 20 matched AI keywords:")
print(keyword_summary.to_string(index=False))

# 7. Save results
keyword_summary.to_csv(
    REPORT_DIR / "top_ai_keywords.csv",
    index=False
)

# 8. Plot
if not keyword_summary.empty:
    plot_df = keyword_summary.sort_values(
        "publication_count"
    )

    plt.figure(figsize=(10, 7))

    plt.barh(
        plot_df["ai_keyword"],
        plot_df["publication_count"]
    )

    plt.title("Top AI Keywords in AI-Identified Publications")
    plt.xlabel("Number of Unique Publications")
    plt.ylabel("Matched AI Keyword")

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "top_ai_keywords.png",
        dpi=300
    )

    plt.show()

print("\nAI keyword EDA completed.")
