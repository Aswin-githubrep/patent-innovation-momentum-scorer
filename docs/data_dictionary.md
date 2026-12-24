# PIMS processed data dictionary

## `pims_final_scorecard.csv`
- `technology_id`, `technology`: project taxonomy identifiers and labels.
- `cagr_pct`: annualized growth indicator.
- `recent_activity_change_pct`: percentage change between mean fractional family activity in 2014–2018 and 2019–2023.
- `growth_score`, `activity_score`: percentile ranks across eligible categories.
- `provisional_momentum_score`: equal-weight average of those two percentile ranks.
- `assigned_families`: mapped families in the BigQuery output.
- `review_rate_pct`, `confidence_status`: mapping review diagnostics.
- `citation_status`, `citation_component_status`: citation impact excluded because candidate table did not contain citation arrays.
- `score_status`, `methodology_note`: interpretation flags.

## `pims_annual_technology_activity.csv`
One row per technology and priority year (six categories × 26 years). `fractional_families` is the sum of family fractional weights; `distinct_families` is the number of unique families assigned to that category; `publications` is the associated publication count.

## `pims_diversification_metrics.csv`
One row per priority year. `hhi` is the sum of squared technology shares; `shannon_entropy` is Shannon entropy; `normalized_entropy` divides entropy by ln(6); `observed_categories` counts categories with nonzero assignments. The snapshot has five observed categories, not six.

## `pims_technology_confidence.csv`
Technology-level assignment diagnostics. Assignment counts represent mapping rows, not unique publications; a publication can have multiple CPC mappings. `review_rate_pct` is therefore an assignment-row review rate.
