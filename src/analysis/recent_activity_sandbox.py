from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Paths and comparison windows
# --------------------------------------------------

INPUT_FILE = Path(
    "data/interim/historical_family_dataset_v2.csv"
)

REPORT_DIR = Path("reports")
FIGURE_DIR = REPORT_DIR / "figures"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

PREVIOUS_START = 2020
PREVIOUS_END = 2022

RECENT_START = 2023
RECENT_END = 2025


# --------------------------------------------------
# 2. Load historical family-level data
# --------------------------------------------------

df = pd.read_csv(
    INPUT_FILE,
    dtype="string",
    keep_default_na=False
)

df["priority_year"] = pd.to_numeric(
    df["priority_year"],
    errors="coerce"
)

df = df.dropna(subset=["priority_year"]).copy()
df["priority_year"] = df["priority_year"].astype(int)

# Keep only OECD AI-identified families
ai_df = df[
    df["ai_classification_oecd2025"].str.strip() == "AI"
].copy()

print("Historical families:", len(df))
print("AI-identified families:", len(ai_df))


# --------------------------------------------------
# 3. Calculate annual AI-family counts
# --------------------------------------------------

annual_counts = (
    ai_df.groupby("priority_year")
    .size()
    .sort_index()
)

# Keep every year in the comparison range.
# Missing years remain NaN, not zero.
all_years = range(PREVIOUS_START, RECENT_END + 1)

annual = annual_counts.reindex(all_years)

annual_df = annual.rename(
    "ai_families"
).to_frame()

annual_df.index.name = "year"

annual_df["observed"] = annual_df["ai_families"].notna()

print("\nAnnual AI-family observations:")
print(annual_df.to_string())


# --------------------------------------------------
# 4. Assess comparison-window coverage
# --------------------------------------------------

def assess_window(start_year, end_year, period_name):

    window = annual_df.loc[start_year:end_year]

    expected_years = end_year - start_year + 1
    observed_years = int(window["observed"].sum())

    complete = (
        len(window) == expected_years
        and window["observed"].all()
    )

    annual_average = (
        window["ai_families"].mean()
        if complete else None
    )

    return {
        "period": period_name,
        "start_year": start_year,
        "end_year": end_year,
        "expected_years": expected_years,
        "observed_years": observed_years,
        "coverage_pct": round(
            observed_years / expected_years * 100, 2
        ),
        "complete_coverage": complete,
        "annual_average": (
            round(annual_average, 2)
            if annual_average is not None else None
        )
    }


previous_result = assess_window(
    PREVIOUS_START,
    PREVIOUS_END,
    "Previous period"
)

recent_result = assess_window(
    RECENT_START,
    RECENT_END,
    "Recent period"
)


# --------------------------------------------------
# 5. Calculate recent activity ratio
# --------------------------------------------------

both_windows_complete = (
    previous_result["complete_coverage"]
    and recent_result["complete_coverage"]
)

if both_windows_complete:

    previous_average = previous_result["annual_average"]
    recent_average = recent_result["annual_average"]

    if previous_average > 0:

        recent_activity_ratio = (
            recent_average / previous_average
        )

        activity_change_pct = (
            (recent_activity_ratio - 1) * 100
        )

        comparison_status = "COMPARABLE"

    else:
        recent_activity_ratio = None
        activity_change_pct = None
        comparison_status = "ZERO_PREVIOUS_BASELINE"

else:
    recent_activity_ratio = None
    activity_change_pct = None
    comparison_status = "INSUFFICIENT_COVERAGE"


# --------------------------------------------------
# 6. Prepare comparison report
# --------------------------------------------------

summary_df = pd.DataFrame([
    previous_result,
    recent_result
])

summary_df["comparison_status"] = comparison_status
summary_df["recent_activity_ratio"] = recent_activity_ratio
summary_df["activity_change_pct"] = activity_change_pct


# --------------------------------------------------
# 7. Display results
# --------------------------------------------------

print("\n--- RECENT ACTIVITY COVERAGE AUDIT ---")

print(summary_df.to_string(index=False))

if comparison_status == "COMPARABLE":

    print("\nRecent activity ratio:", round(
        recent_activity_ratio, 3
    ))

    print("Change in annual average:", round(
        activity_change_pct, 2
    ), "%")

else:
    print(
        "\nRecent activity comparison cannot be calculated."
    )
    print(
        "Reason: one or both comparison windows have "
        "incomplete annual observations."
    )


# --------------------------------------------------
# 8. Save results
# --------------------------------------------------

annual_df.reset_index().to_csv(
    REPORT_DIR / "actual_recent_activity_annual_v2.csv",
    index=False
)

summary_df.to_csv(
    REPORT_DIR / "actual_recent_activity_comparison_v2.csv",
    index=False
)

print("\nSaved:")
print("reports/actual_recent_activity_annual_v2.csv")
print("reports/actual_recent_activity_comparison_v2.csv")


# --------------------------------------------------
# 9. Visualise observed annual AI-family activity
# --------------------------------------------------

plt.figure(figsize=(9, 5))

plt.plot(
    annual_df.index,
    annual_df["ai_families"],
    marker="o",
    label="Observed annual AI families"
)

plt.axvline(
    x=2022.5,
    linestyle="--",
    label="Comparison window boundary"
)

plt.title("AI Patent Family Activity: Recent Period Coverage")
plt.xlabel("Earliest Priority Year")
plt.ylabel("AI Patent Families")

plt.xticks(list(all_years))
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "actual_recent_activity_v2.png",
    dpi=300
)

plt.show()

print("\nRecent activity analysis completed.")