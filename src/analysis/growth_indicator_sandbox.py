from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Paths
# --------------------------------------------------

INPUT_FILE = Path(
    "data/interim/historical_family_dataset_v2.csv"
)

REPORT_DIR = Path("reports")
FIGURE_DIR = REPORT_DIR / "figures"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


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
# 3. Annual AI-family counts
# --------------------------------------------------

annual_counts = (
    ai_df.groupby("priority_year")
    .size()
    .sort_index()
)

if annual_counts.empty:
    raise ValueError("No AI-identified families found in the dataset.")

# Create a continuous calendar-year index.
# Missing years remain NaN: they are unobserved, not zero.
all_years = range(
    annual_counts.index.min(),
    annual_counts.index.max() + 1
)

annual = annual_counts.reindex(all_years)
annual.index.name = "year"

growth_df = annual.rename(
    "ai_families"
).to_frame()

growth_df["observed"] = growth_df["ai_families"].notna()


# --------------------------------------------------
# 4. Year-over-year growth
# --------------------------------------------------

growth_df["yoy_growth_pct"] = (
    growth_df["ai_families"].pct_change(fill_method=None) * 100
)

# Growth is meaningful only when both adjacent years
# have actual observations.
consecutive = (
    growth_df["observed"]
    & growth_df["observed"].shift(1, fill_value=False)
)

growth_df.loc[~consecutive, "yoy_growth_pct"] = pd.NA


# --------------------------------------------------
# 5. Three-year moving average
# --------------------------------------------------

# Requires three consecutive observed calendar years.
growth_df["moving_average_3yr"] = (
    growth_df["ai_families"].rolling(
        window=3,
        min_periods=3
    ).mean()
)


# --------------------------------------------------
# 6. Identify continuous observed periods
# --------------------------------------------------

observed_years = growth_df.index[
    growth_df["observed"]
].tolist()

segments = []

if observed_years:
    segment_start = observed_years[0]
    previous_year = observed_years[0]

    for year in observed_years[1:]:
        if year != previous_year + 1:
            segments.append((segment_start, previous_year))
            segment_start = year

        previous_year = year

    segments.append((segment_start, previous_year))


# --------------------------------------------------
# 7. Calculate CAGR only within continuous periods
# --------------------------------------------------

segment_results = []

for start_year, end_year in segments:

    start_value = int(growth_df.loc[start_year, "ai_families"])
    end_value = int(growth_df.loc[end_year, "ai_families"])

    duration = end_year - start_year

    if duration > 0 and start_value > 0:
        cagr = (
            (end_value / start_value) ** (1 / duration) - 1
        ) * 100
    else:
        cagr = None

    segment_results.append({
        "start_year": start_year,
        "end_year": end_year,
        "start_ai_families": start_value,
        "end_ai_families": end_value,
        "duration_years": duration,
        "cagr_pct": round(cagr, 2) if cagr is not None else None
    })

segments_df = pd.DataFrame(segment_results)


# --------------------------------------------------
# 8. Display results
# --------------------------------------------------

print("\nAnnual AI-family growth indicators:")
print(growth_df.round(2).to_string())

print("\nContinuous observed periods:")
print(segments_df.to_string(index=False))

print("\nGrowth coverage summary:")
print("Observed years:", len(observed_years))
print("Continuous periods:", len(segments))
print(
    "Valid consecutive year-to-year pairs:",
    int(consecutive.sum())
)


# --------------------------------------------------
# 9. Save results
# --------------------------------------------------

growth_df.reset_index().to_csv(
    REPORT_DIR / "actual_growth_indicators_v2.csv",
    index=False
)

segments_df.to_csv(
    REPORT_DIR / "actual_growth_segments_v2.csv",
    index=False
)

print("\nSaved:")
print("reports/actual_growth_indicators_v2.csv")
print("reports/actual_growth_segments_v2.csv")


# --------------------------------------------------
# 10. Visualise actual AI-family activity
# --------------------------------------------------

plt.figure(figsize=(10, 6))

plt.plot(
    growth_df.index,
    growth_df["ai_families"],
    marker="o",
    label="Observed annual AI families"
)

plt.plot(
    growth_df.index,
    growth_df["moving_average_3yr"],
    marker="s",
    label="3-year moving average"
)

plt.title("Observed AI Patent Family Activity")
plt.xlabel("Earliest Priority Year")
plt.ylabel("AI Patent Families")
plt.xticks(growth_df.index, rotation=45)
plt.legend()
plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "actual_ai_family_growth_v2.png",
    dpi=300
)

plt.show()

print("\nActual growth indicator analysis completed.")