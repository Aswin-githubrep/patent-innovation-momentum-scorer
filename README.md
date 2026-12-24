# Patent Innovation Momentum Scorer (PIMS)

PIMS is a research prototype for identifying AI-related patent activity, mapping patent families into a project-specific six-area AI technology taxonomy, comparing relative technology momentum, and exploring patent text through semantic search and unsupervised clustering.

> \*\*Research limitation:\*\* PIMS is not a complete worldwide patent census, a validated technology forecast, or an investment recommendation. Its momentum score is relative to eligible categories in the current analytical snapshot. The NLP workflow uses a reproducible, year-balanced sample of 5,200 patent families, not the full BigQuery corpus.

## What is included

* OECD 2025-inspired AI patent identification reference files and classifier.
* Project-specific six-category taxonomy and CPC/evidence mapping references.
* BigQuery-derived processed snapshots under `data/processed/`.
* Patent text preprocessing, Sentence Transformer embeddings, cosine-similarity search, UMAP/HDBSCAN clustering, and TF-IDF cluster keywords under `src/nlp/`.
* Streamlit dashboard under `dashboard/app.py`, including the existing momentum analytics and the NLP patent discovery section.
* Historical pilot methodology and reproducibility reports under `docs/historical\_pilot/`.

## Dashboard setup

Python 3.10+ is recommended. Use a virtual environment.

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
streamlit run dashboard/app.py
```

The dashboard reads local CSV snapshots from `data/processed/` and NLP outputs from `data/clusters/`. It does not connect to BigQuery at runtime and does not require BigQuery credentials.

## NLP workflow

The NLP workflow is designed for 5,200 patent families selected with up to 200 families per earliest publication year (2000–2025). The balanced sample supports exploratory comparison across years; it must not be used to estimate population-level patent volumes, technology prevalence, or global market share.

The processing sequence is:

1. Clean patent titles and abstracts into `data/interim/pims\_nlp\_cleaned.csv`.
2. Generate 384-dimensional, L2-normalized embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
3. Search patents by encoding a natural-language query and ranking cached document embeddings by cosine similarity.
4. Reduce embeddings with UMAP and group dense regions using HDBSCAN.
5. Extract cluster-level keywords with TF-IDF and display cluster profiles, a 2D UMAP projection, and example patent-family records in the dashboard.

See [`docs/NLP\_WORKFLOW.md`](docs/NLP_WORKFLOW.md) for commands, generated artifacts, current run results, and interpretation limits.

### Rebuild NLP artifacts

Run these from the repository root. The input CSV is the exported year-balanced BigQuery sample.

```powershell
python -m src.nlp.preprocess\_patents --input data/raw/pims\_nlp\_sample.csv
python -m src.nlp.generate\_embeddings
python -m src.nlp.cluster\_patents
```

Embedding generation downloads/loads the Sentence Transformer model and can take several minutes. Do not rerun it unless the cleaned corpus or model changes. Semantic search and clustering reuse the saved embeddings.

Example semantic search:

```powershell
python -m src.nlp.semantic\_search --query "deep learning for image recognition" --top-k 10
```

## Processed data

|File|Description|
|-|-|
|`data/processed/pims\_final\_scorecard.csv`|Six-category provisional scorecard, including T6 status|
|`data/processed/pims\_annual\_technology\_activity.csv`|Annual family and publication activity by technology, 2000–2025|
|`data/processed/pims\_diversification\_metrics.csv`|Annual HHI and normalized Shannon entropy|
|`data/processed/pims\_technology\_confidence.csv`|Mapping assignment counts, review counts and confidence labels|
|`data/processed/pims\_annual\_family\_activity.csv`|Overall candidate-family annual activity series|

## Score interpretation

The current provisional momentum score is the equal-weight average of two cross-category percentile ranks:

1. CAGR over the 2014–2023 endpoints (nine-year exponent in the calculation).
2. Change in mean annual fractional family activity between 2014–2018 and 2019–2023.

This is a relative comparison within the current dataset, not a 0–100 absolute innovation measure. T6 is not scored because it has no mapped assignments. Citation impact is not included. Scores should be interpreted alongside mapping confidence and coverage.

\*\*Taxonomy version note:\*\* The taxonomy mapping was updated after the v1 scorecard snapshot. The scorecard was not recomputed; NLP validation uses the updated mapping.



## Important limitations

* Google Patents BigQuery records are publication-level records; family aggregation is required to avoid double counting related publications.
* The candidate extraction is not the full source population. Counts in the candidate tables must not be described as all global patents.
* The OECD AI identification approach was developed using PCT applications. Applying it to worldwide records requires coverage and language validation.
* The project taxonomy is custom and should not be represented as an official OECD or WIPO taxonomy.
* T3 (NLP) and T5 (Robotics) have high mapping-review rates in this snapshot. T6 has no mapped assignments; this is insufficient mapped evidence, not proof of no activity.
* The review rate in the BigQuery confidence export is calculated over mapping-assignment rows. A publication may have multiple CPC assignments; it is not a unique-publication review rate.
* 2024–2025 cohorts may be incomplete because of publication and family maturation. Do not interpret recent declines as real innovation declines.
* Citation impact is unavailable in the saved candidate table and excluded from the score.
* The NLP sample is year-balanced and not population-representative. Cluster counts and shares describe this sample only.
* HDBSCAN may label records as noise when they do not belong to sufficiently dense groups. Noise does not mean a patent is invalid or irrelevant.
* UMAP is an exploratory 2D projection. Visual distances and cluster separation should not be interpreted as precise quantitative similarity measurements.
* TF-IDF keywords are automatically generated descriptors, not manually validated technology labels.
* Semantic similarity scores are ranking signals, not probabilities, classification confidence, or legal assessments of patent similarity.
* BigQuery query logic and outputs should be retained in the project workspace. The repository contains local snapshots, not the full 2.76-million-row candidate table.
* Family counts in the confidence export cover all assigned families in the family-level mapping table, while annual activity covers only families with priority years from 2000 through 2025. Families outside that analysis window are excluded from annual trends.



\### NLP Cluster Validation



The baseline HDBSCAN configuration (`min\_cluster\_size=20`) produced 53 clusters, with 3,101 of 5,200 families clustered and 2,099 classified as noise.



\- Weighted purity: \*\*81.69%\*\*, compared with a \*\*48.49%\*\* single-cluster majority-category reference.

\- ARI: \*\*0.0553\*\*

\- Homogeneity: \*\*0.6831\*\*

\- Completeness: \*\*0.1751\*\*



Purity includes assigned multi-label families; ARI, homogeneity and completeness use single-label, non-noise families only. The results indicate category concentration within clusters but limited overall alignment with the broad T1–T6 taxonomy.



The NLP dataset is a year-balanced exploratory sample, not the full patent population. It is used for semantic analysis and clustering, not for estimating population-level patent volumes or technology momentum.

The test suite covers AI patent classification, preprocessing, embedding generation, semantic search, and the clustering pipeline (`tests/test\_cluster\_patents.py`).

Clustering was also executed successfully on the 5,200-family sample, and the generated dashboard visualization and cluster inspection table were manually checked.



## Reproducibility and repository hygiene

* Reference CSVs are in `data/reference/ai\_patent\_reference\_v2/`.
* Python scripts are under `src/processing/`, `src/analysis/`, and `src/nlp/`.
* Dashboard inputs for the momentum analysis are versioned CSV snapshots in `data/processed/`.
* NLP sample, cleaned corpus, embeddings, and cluster outputs are stored under `data/raw/`, `data/interim/`, `data/embeddings/`, and `data/clusters/`.
* Do not commit `.env`, EPO credentials, raw backfiles, or large raw XML extracts.
* Preserve the generated NLP artifacts if the dashboard is expected to display the NLP section without rerunning the pipeline.

## Repository layout

```text
.
├── dashboard/app.py
├── data/
│   ├── raw/
│   ├── interim/
│   ├── processed/
│   ├── reference/
│   ├── embeddings/
│   └── clusters/
├── docs/
│   ├── historical\_pilot/
│   └── NLP\_WORKFLOW.md
├── src/
│   ├── analysis/
│   ├── nlp/
│   └── processing/
├── sql/
├── tests/
├── .gitignore
├── README.md
└── requirements.txt
```

