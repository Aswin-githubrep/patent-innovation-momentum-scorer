# PIMS NLP workflow: method and reproducibility

## Purpose and scope

The NLP workflow adds semantic retrieval and exploratory clustering to the existing Patent Innovation Momentum Scorer. It complements, but does not replace, the BigQuery-based AI patent identification, six-area taxonomy, family aggregation, or relative momentum analysis.

The workflow operates on a **year-balanced sample of 5,200 patent families**, selected with up to 200 families per earliest publication year from 2000 through 2025. It is not run over the full BigQuery candidate table. Because the sample is balanced by year rather than drawn proportionally to yearly population size, its cluster counts and shares are descriptive of this sample only.

## Pipeline

### 1\. Text preprocessing

Module: `src/nlp/preprocess\_patents.py`

* Reads the exported sample CSV.
* Normalizes whitespace and decodes HTML entities.
* Validates family identity, year, and usable text.
* Combines title and abstract into `document\_text`.
* Writes `data/interim/pims\_nlp\_cleaned.csv`.

Command:

```powershell
python -m src.nlp.preprocess\_patents --input data/raw/pims\_nlp\_sample.csv
```

### 2\. Semantic embeddings

Module: `src/nlp/generate\_embeddings.py`

* Model: `sentence-transformers/all-MiniLM-L6-v2`.
* Vector size: 384 dimensions.
* Output vectors are float32 and L2-normalized.
* The manifest preserves the document/family ordering used by the embedding matrix.

Generated files:

* `data/embeddings/pims\_patent\_embeddings.npy`
* `data/embeddings/pims\_embedding\_manifest.csv`
* `data/embeddings/pims\_embedding\_metadata.json`

Command:

```powershell
python -m src.nlp.generate\_embeddings
```

Embedding generation is the expensive stage. Reuse the saved vectors unless the source corpus or model changes.

### 3\. Semantic search

Module: `src/nlp/semantic\_search.py`

A natural-language query is encoded with the same Sentence Transformer. Since both query and document vectors are L2-normalized, their dot product is equivalent to cosine similarity. Results are returned in descending similarity order.

Example:

```powershell
python -m src.nlp.semantic\_search --query "deep learning for image recognition" --top-k 10
```

The similarity value is a retrieval/ranking signal. It is not a probability, a patent classification confidence, or a legal opinion about novelty or infringement. Retrieved examples should be reviewed by a subject-matter expert for consequential use.

### 4\. UMAP and HDBSCAN clustering

Module: `src/nlp/cluster\_patents.py`

Current run configuration:

* UMAP cluster representation: 5 dimensions, cosine metric, `n\_neighbors=15`, `min\_dist=0.0`, fixed random seed.
* HDBSCAN: Euclidean metric on the reduced cluster representation, `min\_cluster\_size=20`, `min\_samples=5`.
* A separate 2D UMAP projection is saved for exploratory visualization.
* Cluster keywords are extracted with cluster-level TF-IDF.

Command:

```powershell
python -m src.nlp.cluster\_patents
```

Generated files:

* `data/clusters/pims\_patent\_clusters.csv`
* `data/clusters/pims\_cluster\_summary.csv`
* `data/clusters/pims\_clustering\_metadata.json`

`cluster\_id = -1` denotes HDBSCAN noise. It means the algorithm did not assign that document to a sufficiently dense cluster under the selected configuration; it does not mean the patent is invalid or irrelevant.

### NLP clustering validation



The exploratory HDBSCAN clusters were compared with the project's T1–T6 taxonomy. The baseline configuration uses `min\_cluster\_size=20`, producing 53 non-noise clusters and 40.37% noise on the 5,200-family sample.



A parameter sensitivity experiment compared minimum cluster sizes of 10, 20, and 40. Taxonomy-based validation produced 81.69% weighted cluster purity and an ARI of 0.0553 after the CPC mapping updates. These are exploratory measures, not ground-truth clustering accuracy.



\### Taxonomy Validation Summary



For the baseline clustering (`min\_cluster\_size=20`):



\- Sample families: 5,200

\- Non-noise families: 3,101

\- Assigned non-noise families: 1,842

\- Weighted cluster purity: 81.69%

\- Single-cluster majority-category reference: 48.49%

\- ARI: 0.0553

\- Homogeneity: 0.6831

\- Completeness: 0.1751



The purity calculation retains multi-label category memberships. ARI, homogeneity and completeness are calculated on the 1,630 single-label, non-noise families. These metrics evaluate agreement with the project's broad taxonomy; they do not establish that the semantic clusters are scientifically correct or represent ground-truth technology categories.



The NLP sample is year-balanced and is used for semantic retrieval and exploratory clustering. Patent volume, annual trends, and relative momentum analysis use the separate BigQuery-derived analytical dataset. NLP cluster membership does not determine the core PIMS momentum score.



See \[`docs/NLP\_WORKFLOW.md`](docs/NLP\_WORKFLOW.md) for the validation methodology, parameter sensitivity results, CPC mapping changes, and limitations.

## Recorded run

The completed run processed 5,200 patent families:

|Measure|Result|
|-|-:|
|Documents|5,200|
|Clusters excluding noise|53|
|Assigned to clusters|3,101 (59.6%)|
|Noise documents|2,099 (40.4%)|
|Minimum cluster size|20|
|Minimum samples|5|

The cluster summary contains 53 non-noise cluster profiles plus the noise group. The current run produced recognizable keyword groupings spanning image processing/computer vision, machine learning, medical applications, language/translation, speech, recommendation systems, vehicles, and energy-related topics. These are provisional, automatically generated descriptors and have not been manually validated as a formal taxonomy.

## Dashboard

Run:

```powershell
streamlit run dashboard/app.py
```

The NLP patent discovery section reads the generated cluster CSVs and displays:

* Sample and cluster summary metrics.
* Cluster-size and TF-IDF keyword profiles.
* An interactive 2D UMAP projection.
* Optional display of HDBSCAN noise points.
* Cluster filtering and example patent-family records.

The 2D map is an exploratory projection. Apparent distances and gaps are affected by dimensionality reduction and should not be treated as calibrated similarity measurements. The example patent records are illustrative records from the selected cluster, not a ranked list of representative patents.

## Validation status

The latest full pytest run collected 27 tests and passed all 27.

The test suite covers AI patent classification, preprocessing, embedding generation, semantic search, and the clustering pipeline (`tests/test\_cluster\_patents.py`).

Clustering was also executed successfully on the 5,200-family sample, and the generated dashboard visualization and cluster inspection table were manually checked.



## Limitations and responsible interpretation

1. **Sample representativeness:** Year-balanced sampling is useful for exploring temporal coverage but does not preserve the true year-by-year population distribution. Do not use these sample counts to estimate global patent volumes, prevalence, or market share.
2. **Noise share:** 40.4% of the sample was labelled noise in this run. This is a property of the chosen representation and HDBSCAN configuration, not a measure of patent quality.
3. **Automatic keywords:** TF-IDF terms summarize frequent distinguishing words in a cluster. They can be generic or mixed and are not expert-approved labels.
4. **UMAP visualization:** The 2D layout is intended for exploration, not measurement.
5. **Semantic search:** Similarity scores rank text embeddings; they do not establish legal, technical, or commercial equivalence.
6. **Coverage and language:** The underlying AI candidate identification and English text availability impose coverage limitations. The NLP sample should be understood within those upstream constraints.
7. **Reproducibility:** Preserve the cleaned corpus, embedding manifest, model name, metadata, and cluster outputs together. Do not reorder the manifest independently of the embedding matrix.

## Rebuild sequence

From the repository root:

```powershell
python -m src.nlp.preprocess\_patents --input data/raw/pims\_nlp\_sample.csv
python -m src.nlp.generate\_embeddings
python -m src.nlp.cluster\_patents
streamlit run dashboard/app.py
```

For ordinary dashboard use, the preprocessing, embedding, and clustering stages do not need to be rerun if the corresponding generated artifacts are already present.


\### HDBSCAN Parameter Sensitivity



A sensitivity experiment evaluated three `min\_cluster\_size` values (10, 20 and 40), keeping `min\_samples=5`, UMAP configuration, and random seed fixed. The same 5D UMAP projection was reused across all three experiments.



| Min cluster size | Clusters | Clustered families | Noise families | Noise % | Weighted purity | Majority baseline | ARI | Homogeneity | Completeness |

|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|

| 10 | 99 | 2,997 | 2,203 | 42.37% | 83.16% | 49.00% | 0.0382 | 0.7295 | 0.1594 |

| 20 | 53 | 3,101 | 2,099 | 40.37% | 81.69% | 48.49% | 0.0553 | 0.6831 | 0.1751 |

| 40 | 2 | 5,200 | 0 | 0.00% | 49.76% | 49.61% | -0.0001 | 0.0010 | 0.0526 |



The majority baseline is the dominant category's share of all category memberships among assigned, non-noise families, treating all eligible families as one cluster. It is a reference point, not a random-chance baseline. The eligible population therefore differs across parameter settings.



For `min\_cluster\_size=20`, weighted purity was 81.69%, compared with a 48.49% single-cluster majority-category reference. Purity includes multi-label families and retains all their category memberships. ARI, homogeneity and completeness use only single-label, non-noise families (1,630 for the baseline setting).



The 10 setting produced 99 clusters and more noise, while the 40 setting produced only two broad clusters and no noise. The 20 setting was retained as a practical compromise between cluster granularity and noise. It is not claimed to be a statistically optimal parameter setting.



Homogeneity indicates how strongly clusters concentrate individual taxonomy labels; completeness indicates how consistently families of the same taxonomy label are grouped together. The higher homogeneity and low completeness at the baseline setting suggest that clusters tend to concentrate on particular categories, while broad taxonomy categories are distributed across multiple semantic clusters. The low ARI indicates limited overall agreement between the semantic clusters and the broad T1–T6 taxonomy.

\### Validation results after CPC mapping updates



| Measure | Result |

|---|---:|

| Sample families | 5,200 |

| HDBSCAN noise families | 2,099 (40.37%) |

| Assigned families, including assignments with review | 3,132 (60.23%) |

| Review-only families | 652 (12.54%) |

| Unmapped families | 1,416 (27.23%) |

| Single-label families | 2,789 |

| Multi-label families | 343 |

| Non-noise clusters evaluated | 53 |

| Assigned non-noise families used for purity | 1,842 |

| Weighted cluster purity | 81.69% |

| ARI on single-label, non-noise families | 0.0553 |

| Families evaluated for ARI | 1,630 |



\### CPC mapping updates



Two CPC mapping entries were added to the project-specific taxonomy:



\- `G06F18` → T1, CONTEXTUAL. Patent text must support an AI or machine-learning method.

\- `G06V30` → T2, DIRECT. Covers character recognition and document-oriented image recognition.



The validation was rerun using the updated mapping. Compared with the previous mapping, the number of completely unmapped families decreased from 1,921 to 1,416. The number of families with assignments, including those carrying review flags, increased from 2,996 to 3,132.



The review workload also increased. Review-only families rose from 283 to 652, while assigned-with-review families rose from 259 to 757. These results indicate improved mapping coverage alongside additional cases requiring manual review; they do not establish that every newly covered family is definitively an AI patent.



\### Interpretation



Purity measures the concentration of mapped technology-category memberships within clusters. It is not classification accuracy or evidence of ground-truth semantic correctness.



ARI measures agreement between cluster membership and the six-category taxonomy on the eligible single-label, non-noise subset. Its low value indicates limited alignment between the unsupervised semantic clusters and the broad project taxonomy.



The taxonomy and semantic clusters represent different kinds of structure. The clusters remain exploratory and are not used to calculate the core PIMS technology momentum score. Cluster-level momentum scoring has not been implemented.



The sample is year-balanced and not population-representative. These validation results describe the selected sample only.

