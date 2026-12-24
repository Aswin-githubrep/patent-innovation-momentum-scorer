# Appendix A — PIMS v2 Reproducibility and File Inventory

**Project:** Patent Innovation Momentum Scorer (PIMS)  
**Version:** v2 pilot  
**Inventory date:** 19 December 2026  
**Environment:** Windows PowerShell, Python 3.13.7

## A1. Environment and dependency record

The Python environment was captured using `pip freeze`.

- Python version: 3.13.7
- Environment snapshot: `reports/requirements_snapshot.txt`
- Project dependency file: `requirements.txt`

The environment snapshot records pinned versions of installed packages. It is a full environment capture, not necessarily a minimal list of packages required by PIMS.

Notable packages include pandas 3.0.5, NumPy 2.3.4, lxml 6.1.2 and Matplotlib 3.11.2.

## A2. Project structure

The project-wide inventory contains 357 listed files across the following areas:

| Directory / area | Contents |
|---|---|
| `data/raw/` | DOCDB and OPS XML source files |
| `data/interim/` | Parsed, consolidated, classified and family-level datasets |
| `data/reference/` | OECD AI identification references and project technology taxonomy files |
| `data/reports/` | Earlier OPS exploratory analysis outputs |
| `src/processing/` | XML parsing, consolidation, classification, family aggregation and technology mapping |
| `src/processing/acquisition/` | OPS authentication, client and acquisition utilities |
| `src/analysis/` | EDA, indicator analysis and scoring prototypes |
| `tests/` | Classifier tests |
| `docs/` | Project technology taxonomy documentation |
| `reports/` | Pilot analysis outputs, figures, inventories and environment snapshot |

The inventory also contains root-level project files, including `requirements.txt`, `.gitignore`, `check.py` and a development roadmap image.

The generated inventory is `reports/project_inventory.csv`.

## A3. Raw source data

### DOCDB

The inventory confirms the DOCDB sample:

`data/raw/docdb_sample/DOCDB-202538-Amend-PubDate20250912AndBefore-IN-0001.xml`

This file contains the 24-record India sample used in the v2 consolidation.

### OPS

The inventory confirms multiple OPS source collections, including:

- `ops_related_cpc_test`
- `ops_related_cpc_test_2000_2025`
- `ops_related_cpc_test_2010`
- `ops_related_cpc_test_2020`
- `ops_related_cpc_test_2020_middle`
- `ops_related_cpc_test_2020_page2`
- `ops_related_cpc_test_2020_page3`
- `ops_test`

These collections contain bibliographic XML files and search-response XML files. Their presence documents the acquisition and exploration history; it does not imply that every XML file contributed to the final v2 dataset.

## A4. Reference data

The inventory confirms the reference directory:

`data/reference/ai_patent_reference_v2/`

Files include:

- `core_ai_cpc.csv`
- `ai_related_cpc.csv`
- `ai_keywords.csv`
- `cpc_technology_mapping.csv`
- `technology_evidence_terms.csv`
- `cpc_mapping_review.csv`
- `reference_manifest.csv`
- `README.md`

Backup copies of the CPC technology mapping and evidence terms are also retained.

The OECD-based AI identification references and the project-specific technology taxonomy serve different purposes and should remain documented as separate methodological layers.

## A5. Intermediate datasets

The inventory confirms both earlier and v2 intermediate datasets.

The v2 pipeline datasets include:

- `data/interim/parsed_patents.csv`
- `data/interim/pilot_patents_consolidated_v2.csv`
- `data/interim/pilot_patents_ai_classified_v2.csv`
- `data/interim/family_level_patents_v2.csv`
- `data/interim/historical_family_dataset_v2.csv`
- `data/interim/provisional_2026_family_dataset_v2.csv`
- `data/interim/pilot_patents_technology_classified_v2.csv`
- `data/interim/technology_family_assignments_v2.csv`
- `data/interim/technology_mapping_review_v2.csv`
- `data/interim/technology_distribution_v2.csv`

Earlier v1 datasets and exploratory CPC mapping outputs remain in the directory. They are retained for traceability and should not be confused with the final v2 inputs.

## A6. Processing scripts

The current processing scripts include:

- `src/processing/xml_parser.py`
- `src/processing/consolidate_pilot_dataset.py`
- `src/processing/classify_ai_patents.py`
- `src/processing/build_family_dataset.py`
- `src/processing/map_ai_technologies.py`

The project also retains original or earlier script versions, including:

- `build_family_dataset_original.py`
- `original_classify_ai_patents.py`
- `map_ai_technologies_original.py`

These historical copies should not be treated as the active v2 pipeline.

OPS acquisition utilities are retained under `src/processing/acquisition/`. They document the acquisition workflow but do not imply that further acquisition is required for pilot closure.

## A7. Analysis scripts and outputs

The analysis directory contains scripts for:

- Annual family activity and AI classification by year.
- Authority, publication-year and priority-year distributions.
- AI keyword and CPC group analysis.
- Growth indicator readiness and actual-data growth analysis.
- Recent activity analysis.
- Technology diversification and fractional counting.
- Citation impact and citation normalisation prototypes.
- Synthetic score comparisons and sensitivity analysis.

The actual-data v2 report outputs include:

| Output | Purpose |
|---|---|
| `actual_growth_indicators_v2.csv` | Growth indicators |
| `actual_growth_segments_v2.csv` | Continuous observed growth segments |
| `growth_readiness_audit.csv` | Observed-year coverage audit |
| `actual_recent_activity_annual_v2.csv` | Annual recent activity |
| `actual_recent_activity_comparison_v2.csv` | Recent-activity coverage comparison |
| `actual_technology_distribution_v2.csv` | Fractional technology distribution |
| `actual_diversification_metrics_v2.csv` | Diversification metrics |
| `actual_diversification_coverage_v2.csv` | Assignment and review coverage |

Actual-data figures confirmed in `reports/figures/`:

- `actual_ai_family_growth_v2.png`
- `actual_recent_activity_v2.png`
- `actual_technology_distribution_v2.png`

The inventory also confirms earlier EDA figures and synthetic prototype figures.

Synthetic outputs must be clearly labelled as exploratory formula tests. They are not empirical PIMS v2 results.

## A8. Reproducibility commands

Run from the project root.

```powershell
python -m src.processing.xml_parser
python -m src.processing.consolidate_pilot_dataset
python -m src.processing.classify_ai_patents
python -m src.processing.build_family_dataset
python -m src.processing.map_ai_technologies
```

These commands describe the processing sequence. Analysis scripts should be run only after their required v2 datasets have been generated.

Environment capture:

```powershell
python --version
pip freeze > reports/requirements_snapshot.txt
```

Report inventory:

```powershell
Get-ChildItem reports -Recurse -File |
Select-Object FullName, Length, LastWriteTime |
Export-Csv reports/report_inventory.csv -NoTypeInformation
```

Project-wide inventory:

```powershell
Get-ChildItem -Recurse -File |
Where-Object {
    $_.FullName -notmatch '\\(\.git|\.venv|venv|__pycache__)\\' -and
    $_.Name -notmatch '^\.env'
} |
Select-Object @{
    Name='RelativePath'
    Expression={$_.FullName.Substring((Get-Location).Path.Length + 1)}
}, Length, LastWriteTime |
Export-Csv reports/project_inventory.csv -NoTypeInformation
```

The project-wide inventory contains 357 listed files. The `.pytest_cache` directory was not excluded by the filter and appears in the inventory; it is a generated cache, not a project deliverable.

## A9. Reconciliation of v2 results

The completed v2 processing runs reported:

- 149 unique publications.
- 147 unique patent families.
- 142 historical families.
- 5 provisional 2026 families.
- 28 AI-identified publications.
- 28 AI-identified families.
- 25 families with at least one technology assignment.
- 3 historical families pending technology-mapping review.

The publication-level and family-level AI counts happen to be equal in this pilot. They remain distinct measurement units and should not be treated as interchangeable.

The historical and provisional datasets reconcile to the 147-family total.

The technology distribution covers assigned families only. The three review-only families are not included in the fractional distribution.

## A10. Methodological limitations

The pilot is a limited, automotive-biased sample and is not globally representative.

Growth analysis has discontinuous year coverage. The observed annual counts do not support a reliable global growth claim.

Recent-activity coverage is insufficient for a defensible ratio.

Citation impact remains deferred because the current family-level dataset does not contain the citation counts and dates needed for empirical calculation. Citation-related outputs in the project are synthetic prototypes.

The five-family provisional 2026 cohort is too small for robust comparison and must remain separate from the historical cohort.

The dependency snapshot and inventories document the current environment and file structure. They do not by themselves demonstrate successful reproduction on a clean machine.

## A11. Pilot closure checklist

- [x] Record Python version.
- [x] Capture installed dependency versions.
- [x] Generate report inventory.
- [x] Generate project-wide file inventory.
- [x] Verify the presence of source, reference, processing, analysis and test directories.
- [x] Verify the presence of v2 intermediate datasets.
- [x] Verify the presence of actual-data v2 report outputs and figures.
- [x] Identify synthetic prototype outputs separately.
- [x] Document the historical and provisional 2026 distinction.
- [x] Document growth, recent-activity, citation and representativeness limitations.
- [x] Reconcile report and appendix headline results.
- [ ] Archive the final documentation and supporting reproducibility files together.

**Closure rule:** No further data acquisition, taxonomy expansion or scoring experiments are required to close the v2 pilot. Any additional data coverage, citation enrichment or scoring development should be treated as a separately scoped future phase.