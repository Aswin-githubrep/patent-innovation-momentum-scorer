# BigQuery workflow notes

The production-scale extraction and transformation queries were executed interactively in a BigQuery project workspace (dataset `pims_work`). The full 2.76-million-row candidate table and family-level intermediate remain in BigQuery and are intentionally not bundled here.

The following tables were created in BigQuery and exported as local snapshots:

1. `oecd_ai_candidates_2000_2025` — candidate publications for publication dates 2000–2025.
2. `pims_family_level` — candidate patent families.
3. `pims_annual_family_activity` — annual candidate-family activity.
4. `pims_publication_technology` — publication/CPC technology mapping assignments.
5. `pims_family_technology` — family/category assignments with fractional weights.
6. `pims_annual_technology_activity` — six-category annual activity.
7. `pims_growth_metrics` — growth and recent-window indicators.
8. `pims_diversification_metrics` — HHI and normalized Shannon entropy.
9. `pims_technology_confidence` — assignment and review diagnostics.
10. `pims_final_scorecard` and `pims_dashboard_summary` — final scorecard and dashboard summary.

## Important reproducibility note

The targeted OECD-candidate extraction query is included as `pims_bigquery_oecd_candidate_extraction.sql`. The subsequent interactive transformation queries used to create the family, technology, growth, diversification, confidence and scorecard tables are not all preserved as a single end-to-end SQL script. The CSV files in `data/processed/` are the exported analytical snapshots used by the dashboard. Reproducing the full BigQuery-scale workflow therefore requires the public BigQuery source, this extraction query, and reconstruction of the documented downstream transformations. Do not assume the local Python pilot scripts reproduce the BigQuery-scale run without adapting their input schema and scale.

No BigQuery project identifier or credentials are required to run the local dashboard. Replace project and dataset identifiers in the SQL query before running it in your own BigQuery environment.
