# PIMS v1 — Release notes and validation caveats

## Release contents

This release packages the existing PIMS Python code and approved reference files with BigQuery-derived CSV snapshots and a local Streamlit dashboard.

## Data snapshot

The dashboard uses four exported BigQuery tables: final scorecard, annual technology activity, diversification metrics, and technology confidence. It also uses the annual candidate-family activity CSV already present in the project.

## Score formula

The score is an equal-weight average of two percentile ranks calculated across categories with non-null metrics:

- Growth score: percentile rank of CAGR.
- Recent activity score: percentile rank of percentage change between mean fractional family counts in 2014–2018 and 2019–2023.

Citation impact is unavailable and not included. Diversification is reported as a portfolio-level diagnostic and is not added to each technology's score because it is not a category-specific indicator in the current output.

## Interpretation constraints

1. The score is relative to the current candidate dataset and five eligible categories; it is not an absolute innovation score.
2. T6 has no mapped families in the current output. Display it as insufficient data, not zero momentum.
3. T3 and T5 have high review rates and should be interpreted cautiously.
4. The confidence export's `publication_assignments`/review counts are assignment-row counts, not unique publication counts. One publication can generate multiple CPC mapping rows.
5. The current annual activity and technology mapping outputs are not a full global census.
6. The 2024–2025 period is provisional due to publication/family lag and incomplete coverage.
7. Citation impact is not part of this scorecard.

## Validation performed

- The processed exports contain 6 scorecard rows, 156 technology-year rows, 26 diversification-year rows, 6 confidence rows, and 26 annual candidate-family activity rows.
- Annual activity validation confirmed 26 years (2000–2025) per technology, with no duplicate technology-year rows or null/zero family values except T6, which has no mapped assignments.
- Family-count reconciliation confirmed that the difference between all assigned families and annual-period families consists entirely of families with priority years outside 2000–2025.
- Scorecard CAGR and recent-activity values match the corresponding growth-metrics table values exactly in the validation output.
- Final scorecard structure contains 6 rows for 6 distinct technologies: 3 provisional, 2 low-confidence, and 1 insufficient-data category; 1 score is null as expected for T6.
- Existing test suite: 6 tests passed in the packaging environment.

## Not claimed

This release does not claim a trained predictive ML model, a complete global patent census, citation-normalized impact, or fully validated classification across all languages and jurisdictions.

## Historical pilot material

The earlier v2 pilot report and its inventory/reproducibility appendices are retained under `docs/historical_pilot/`. They document a smaller, earlier pilot and should not be interpreted as the current v1 dataset or scorecard results.
