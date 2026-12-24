 
# Patent Innovation Momentum Scorer (PIMS)

A research prototype for analysing AI-related patent activity, comparing technology momentum, and exploring patent text through semantic search and unsupervised clustering.

**Live Dashboard:** [PIMS – Patent Innovation Momentum Scorer](https://patent-innovation-momentum-scorer-pims-patent-analytics.streamlit.app/)

![PIMS Dashboard](docs/images/dashboard.png)
*2024–2025 cohorts are incomplete due to publication lag.*

> **Research limitation:** PIMS is an exploratory research prototype, not a complete worldwide patent census, validated technology forecast, or investment recommendation. Its scores are relative to eligible categories in the current analytical snapshot. The NLP workflow uses a separate year-balanced sample of 5,200 patent families, not the full BigQuery-derived analytical dataset.

## What it does

PIMS has two complementary components:

**1. Core patent analytics**

The BigQuery-derived candidate dataset (about 2.76 million publication records) is used to identify AI-related patent activity, map patent families into a six-category technology taxonomy, calculate relative momentum indicators, and examine annual activity and diversification.

**2. NLP patent exploration**

Uses a reproducible, year-balanced sample of 5,200 patent families to explore patent text through Sentence Transformer embeddings, cosine-similarity search, UMAP dimensionality reduction, HDBSCAN clustering, and TF-IDF keywords.

The NLP sample is exploratory. Its cluster counts and shares must not be interpreted as population-level patent trends or technology prevalence.

## Key results

### Technology momentum scorecard

| Technology | Relative score (0–100) | CAGR | Recent activity change | Confidence |
|---|---:|---:|---:|---|
| T1 — Machine Learning & AI Algorithms | 100 | 48.4% | 515.8% | Preliminary high confidence |
| T2 — Computer Vision | 75 | 31.6% | 244.2% | Preliminary high confidence |
| T3 — Natural Language Processing | 50 | 31.3% | 243.6% | Low confidence |
| T5 — Robotics & Autonomous Systems | 25 | 14.2% | 61.7% | Low confidence |
| T4 — Speech & Audio Intelligence | 0 | 5.0% | 21.1% | Preliminary high confidence |
| T6 — AI Applications & Hardware | Unscored | — | — | Insufficient data |

The scorecard contains five scored categories. The scores are therefore effectively relative ranks within this snapshot, not absolute measures of innovation.

**Taxonomy version note:** The taxonomy mapping was updated after the v1 scorecard snapshot. The scorecard was not recomputed; NLP validation uses the updated mapping.

### NLP clustering results

The baseline HDBSCAN configuration produced:

- **5,200** patent families in the year-balanced sample.
- **53** semantic clusters.
- **3,101** families assigned to clusters (59.6%).
- **2,099** families classified as noise (40.4%).

These figures describe the NLP sample only.

## Features

### Core analytics

- OECD 2025-inspired AI patent identification reference files and classifier.
- Project-specific six-category AI technology taxonomy.
- CPC and evidence-based technology mapping references.
- BigQuery-derived processed analytical snapshots.
- Annual patent-family activity and technology comparisons.
- Relative momentum scorecard and confidence indicators.
- Technology diversification analysis using HHI and normalized Shannon entropy.
- Streamlit dashboard with interactive tables, charts, and filters.

### NLP patent exploration

- Patent title and abstract preprocessing.
- 384-dimensional, L2-normalized Sentence Transformer embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
- Semantic search using cosine similarity.
- UMAP dimensionality reduction.
- HDBSCAN clustering.
- Cluster-level TF-IDF keywords and profiles.
- Interactive 2D UMAP cluster visualization.
- Patent-family inspection by cluster.

Saved embeddings (approximately 7.6 MB) are included in the repository so semantic search can use the existing embeddings without regenerating them.

## Setup

Python 3.10+ is recommended.

Clone the repository:

```bash
git clone https://github.com/Aswin-githubrep/patent-innovation-momentum-scorer.git
cd patent-innovation-momentum-scorer
```

Create and activate a virtual environment.

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run the dashboard

```bash
streamlit run dashboard/app.py
```

The dashboard reads the committed CSV snapshots from `data/processed/` and the NLP outputs from `data/clusters/` and `data/embeddings/`. It does not connect to BigQuery at runtime and does not require BigQuery credentials.

### Run tests

```bash
python -m pytest
```

The repository contains **27 tests** covering classification, preprocessing, embedding generation, semantic search, and clustering pipeline behaviour.

The clustering tests check pipeline structure and output handling on synthetic data. They do not establish scientific validity or prove that the resulting clusters represent ground-truth technology categories.

## NLP workflow and rebuilding artifacts

The NLP workflow uses a year-balanced sample of 5,200 patent families, selected with up to 200 families per earliest publication year from 2000–2025.

The processing sequence is:

1. Clean patent titles and abstracts.
2. Generate 384-dimensional, L2-normalized embeddings.
3. Encode natural-language queries and rank cached document embeddings using cosine similarity.
4. Reduce embeddings with UMAP and cluster dense regions using HDBSCAN.
5. Extract cluster keywords using TF-IDF and display cluster profiles and example patent-family records.

The cleaned corpus, `data/interim/pims_nlp_cleaned.csv`, is generated by the preprocessing step and is not committed to the repository. The dashboard does not require this intermediate file.

To rebuild NLP artifacts, run these commands from the repository root:

```bash
python -m src.nlp.preprocess_patents --input data/raw/pims_nlp_sample.csv
python -m src.nlp.generate_embeddings
python -m src.nlp.cluster_patents
python -m src.nlp.validate_clusters
python -m src.nlp.cluster_sensitivity
```

Example semantic search:

```bash
python -m src.nlp.semantic_search --query "deep learning for image recognition" --top-k 10
```

Embedding generation loads the Sentence Transformer model and can take several minutes. The saved embeddings are already included, so rebuilding them is not required to use the existing semantic-search artifacts.

See [`docs/NLP_WORKFLOW.md`](docs/NLP_WORKFLOW.md) for the detailed workflow, generated artifacts, configuration, and interpretation notes.

## Cluster validation and sensitivity

The baseline clustering configuration uses:

- UMAP: 5 dimensions, `n_neighbors=15`, `min_dist=0`, cosine metric, random seed 42.
- HDBSCAN: `min_cluster_size=20`, `min_samples=5`, Euclidean metric, EOM cluster selection.

### Baseline cluster validation

| Metric | Result |
|---|---:|
| Semantic clusters | 53 |
| Clustered families | 3,101 |
| Noise families | 2,099 |
| Weighted purity | 81.69% |
| Single-cluster majority-category reference | 48.49% |
| Adjusted Rand Index (ARI) | 0.0553 |
| Homogeneity | 0.6831 |
| Completeness | 0.1751 |

Weighted purity includes assigned multi-label families. ARI, homogeneity, and completeness use single-label, non-noise families only.

The 48.49% reference is a single-cluster majority-category comparison, not a random-chance baseline.

The results indicate that the semantic clusters are more concentrated in taxonomy categories than one mixed group. However, they are finer-grained than the six broad T1–T6 categories. This helps explain the relatively low ARI and completeness: individual broad categories can be distributed across multiple semantic clusters.

Purity is not classification accuracy, and these metrics do not establish that the clusters are scientifically validated technology labels.

### HDBSCAN sensitivity analysis

The sensitivity experiment compares three `min_cluster_size` settings while keeping the shared UMAP projection and other HDBSCAN settings fixed.

| `min_cluster_size` | Clusters | Noise (%) | Weighted purity (%) | Majority-category reference (%) | ARI | Homogeneity | Completeness |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 99 | 42.37 | 83.16 | 49.00 | 0.0382 | 0.7295 | 0.1594 |
| 20 | 53 | 40.37 | 81.69 | 48.49 | 0.0553 | 0.6831 | 0.1751 |
| 40 | 2 | 0.00 | 49.76 | 49.61 | -0.0001 | 0.0010 | 0.0526 |

**Interpretation**

- `min_cluster_size=10` produces more clusters and a higher noise share.
- `min_cluster_size=40` collapses the sample into only two clusters, with very low homogeneity.
- `min_cluster_size=20` is retained as a practical balance between cluster granularity and noise. It is not claimed to be mathematically optimal.
- The results show sensitivity to HDBSCAN configuration. Purity, ARI, homogeneity, and completeness measure different aspects of agreement with the broad taxonomy.

The NLP clustering is an exploratory semantic analysis. Cluster-level momentum scoring is not implemented.

## Score interpretation

The current provisional momentum score is the equal-weight average of two cross-category percentile ranks:

1. CAGR over the 2014–2023 endpoints, using a nine-year exponent in the calculation.
2. Change in mean annual fractional family activity between 2014–2018 and 2019–2023.

This is a relative comparison within the current dataset, not a 0–100 absolute innovation measure. With five scored categories, the displayed scores function effectively as relative ranks.

T6 is not scored because it has no mapped assignments. Citation impact is unavailable in the saved candidate table and is excluded from the score.

Scores should be interpreted alongside mapping confidence, mapping coverage, and the limitations of the source data.

## Limitations

- The BigQuery candidate extraction is not a complete worldwide patent census. Candidate counts must not be described as all global patents.
- The OECD AI identification approach was developed using PCT applications. Applying it to worldwide records requires coverage and language validation.
- The six-category technology taxonomy is project-specific, not an official OECD or WIPO taxonomy.
- T3 and T5 have low mapping confidence in this snapshot. T6 has no mapped assignments; this indicates insufficient mapped evidence, not an absence of real-world innovation.
- Mapping review rates are calculated over mapping-assignment rows, not unique publications. A publication may have multiple CPC assignments.
- The 2024–2025 cohorts may be incomplete because of publication and family maturation. Recent declines should not automatically be interpreted as real declines in innovation.
- Citation impact is unavailable and excluded from the scorecard.
- The NLP sample is year-balanced and not population-representative. Its cluster counts and shares cannot be used to estimate population-level patent volumes, technology prevalence, or momentum.
- HDBSCAN noise indicates that records were not assigned to sufficiently dense clusters; it does not mean that a patent is invalid or irrelevant.
- UMAP is an exploratory projection. Visual distances and cluster separation are not precise quantitative similarity measurements.
- TF-IDF keywords are automatically generated descriptors, not manually validated technology labels.
- Semantic similarity scores are ranking signals, not probabilities, classification confidence, or legal assessments of patent similarity.
- Family counts in the confidence export cover all assigned families in the family-level mapping table. Annual activity covers only families with priority years from 2000 through 2025.
- Only the candidate-extraction SQL is preserved in `sql/pims_bigquery_oecd_candidate_extraction.sql`. Downstream BigQuery transformations were run interactively and are not preserved as one end-to-end script. The files under `data/processed/` are exported analytical snapshots. See [`sql/README.md`](sql/README.md).

## Repository layout

```text
.
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   ├── processed/
│   ├── reference/
│   ├── embeddings/
│   └── clusters/
├── docs/
│   ├── historical_pilot/
│   ├── NLP_WORKFLOW.md
│   ├── PIMS_v1_release_notes.md
│   ├── data_dictionary.md
│   └── technology_taxonomy.md
├── sql/
├── src/
│   ├── analysis/
│   ├── nlp/
│   └── processing/
├── tests/
├── .gitignore
├── README.md
└── requirements.txt
```

The `data/interim/` directory is generated locally during preprocessing and is not committed.

## Data sources and references

- **Google Patents Public Data on BigQuery** — source for the candidate patent records and analytical snapshots used by PIMS.
- **Dernis et al. (2025), OECD** — AI patent identification methodology and reference: [https://doi.org/10.1787/d17e9a1a-en](https://doi.org/10.1787/d17e9a1a-en).
- **Sentence-BERT** — sentence and document embeddings used for semantic search.
- **UMAP** — dimensionality reduction used in the clustering workflow.
- **HDBSCAN** — density-based clustering used to group patent-family embeddings.

Check the dataset's license and attribution terms before reusing or redistributing source data. The project's code license does not establish the license of third-party datasets.

## License

The project code is released under the MIT License. See [`LICENSE`](LICENSE).

Third-party datasets and source material remain subject to their own license and attribution terms.

## Author

**Aswin** — [GitHub](https://github.com/Aswin-githubrep)
