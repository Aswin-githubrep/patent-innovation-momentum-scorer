# Patent Innovation Momentum Scorer (PIMS)
## Version 2 — Pilot Methodology and Results Report

**Report date:** 18 December 2026  
**Project stage:** Pilot validation and closure  
**Dataset:** PIMS v2 consolidated pilot dataset

---

## 1. Executive Summary

The Patent Innovation Momentum Scorer (PIMS) is a project to develop a data-driven framework for assessing innovation momentum in artificial intelligence technologies using patent-family activity and related indicators.

The v2 pilot establishes the core processing workflow, from patent-record consolidation and AI identification through family aggregation, technology mapping and indicator calculation.

The consolidated pilot contains:

- **149 unique patent publications**
- **147 unique patent families**
- **28 AI-identified families**
- **34 families requiring AI-classification review**
- **85 families not identified as AI under the applied methodology**

The pilot uses an OECD-based AI patent identification approach and a project-specific six-category technology taxonomy.

Four indicator areas were examined:

1. Growth
2. Recent activity
3. Diversification
4. Citation impact

The results demonstrate that some calculations can be implemented, but the available pilot data does not support a defensible overall innovation momentum score.

Diversification was calculated for the mapped pilot subset. Growth and recent activity were constrained by sparse annual observations. Citation impact could not be calculated because citation information was absent from the v2 family-level dataset.

**The primary outcome of v2 is therefore a validated pilot processing and measurement workflow, not a validated global AI innovation momentum score.**

## 2. Project Objectives and Scope

The project aims to develop a framework that can:

- Identify AI-related patent families.
- Organise AI patent families into technology categories.
- Measure annual patent-family activity.
- Evaluate growth and recent activity.
- Measure the distribution of innovation across technology categories.
- Incorporate citation-based impact measures when suitable data becomes available.

The intended coverage is global patent activity, with historical analysis covering 2000–2025. The 2026 cohort is maintained separately as provisional because publication data for a recent year may be incomplete.

Priority date is used as a proxy for invention timing. Publication date and priority date are distinct and must not be treated interchangeably.

The current pilot is not representative of global AI patent activity. Its findings are intended to validate processing logic and identify data requirements for a larger study.

## 3. Data Sources and Acquisition

### 3.1 Sources used

The pilot combines patent records from:

- **EPO DOCDB:** Used for a sample of global bibliographic patent records.
- **EPO Open Patent Services (OPS):** Used for targeted bibliographic retrieval and enrichment.
- **OECD and WIPO resources:** Used as methodological references for AI patent identification and broader patent-statistics context.

DOCDB and OPS records were processed into a common structure before consolidation.

### 3.2 Pilot acquisition limitations

The current pilot includes selected OPS queries and a DOCDB sample. It is not the result of exhaustive retrieval across all authorities, years and AI technologies.

The OPS records were selected using limited CPC and year-based queries, including automotive-related classifications. Consequently, the pilot has a substantial selection bias towards vehicle and autonomous-system-related records.

The DOCDB contribution consists of 24 Indian patent publications. These records add geographic variety but do not eliminate the overall sampling bias.

The OPS and DOCDB samples had no publication overlap in the consolidation audit.

### 3.3 Data preservation

The processing workflow preserves source information, including source filenames and dataset identifiers, so records can be traced to their acquisition inputs.

Raw source files should remain unchanged. Derived datasets should be reproducible from those source files and processing scripts.

## 4. Dataset Consolidation and Family Aggregation

### 4.1 Consolidated publication dataset

The v2 consolidation process combined the OPS and DOCDB samples.

| Source | Publications |
|---|---:|
| OPS sample records | 125 |
| DOCDB sample records | 24 |
| Total before deduplication | 149 |
| Duplicate publications removed | 0 |
| **Final unique publications** | **149** |

The consolidated output is:

`data/interim/pilot_patents_consolidated_v2.csv`

### 4.2 Family-level aggregation

Publication records were aggregated using patent family identifiers.

| Measure | Result |
|---|---:|
| Unique publications | 149 |
| Unique families | 147 |
| Families with multiple publications | 2 |
| Families using publication fallback | 0 |

The two multi-publication families were retained as single family-level units.

The family-level dataset is:

`data/interim/family_level_patents_v2.csv`

### 4.3 Historical and provisional cohorts

The family dataset was separated into two cohorts:

| Cohort | Families |
|---|---:|
| Historical (2000–2025) | 142 |
| Provisional 2026 | 5 |
| **Total** | **147** |

The historical and provisional datasets are maintained separately:

- `data/interim/historical_family_dataset_v2.csv`
- `data/interim/provisional_2026_family_dataset_v2.csv`

The two cohorts do not overlap in the current pilot.

## 5. AI Patent Identification Methodology

### 5.1 OECD-based identification

The pilot implements the methodology described in:

Dernis, H., Aranda, R., Guellec, D. and Liu, Y. (2025), *Identifying emerging AI technologies using patent data: A semi-automated approach*, OECD Publishing.

The methodology combines CPC classifications with AI-related terminology.

Five core AI CPC groups are used as automatic identification criteria:

- G06N3
- G06N5
- G06N7
- G06N20
- G06F18

An additional set of 95 related CPC groups requires supporting AI keyword evidence in the patent title or abstract.

The implementation uses the associated OECD AI keyword reference list of 274 terms and phrases.

### 5.2 Classification outcomes

The v2 publication-level classification was aggregated to family level.

| AI classification | Families |
|---|---:|
| AI | 28 |
| REVIEW | 34 |
| NOT_IDENTIFIED | 85 |
| **Total** | **147** |

The historical cohort contains 23 AI-identified families. The provisional 2026 cohort contains five.

### 5.3 Interpretation and limitations

`AI` indicates that the record meets the implemented identification criteria.

`REVIEW` indicates that the available evidence is insufficient or requires further examination. It must not automatically be treated as confirmed AI.

`NOT_IDENTIFIED` means the implemented methodology did not identify sufficient evidence. It does not prove that a patent has no AI relevance.

The implementation also has language limitations. English title and abstract evidence may not identify all AI-related patents in non-English records.

The OECD approach was developed using PCT data. Its adaptation to the current worldwide DOCDB/OPS pilot should not be interpreted as proof of equivalent classification performance across all authorities.

## 6. Technology Taxonomy and Mapping

### 6.1 Project taxonomy

The pilot uses six project-defined technology categories.

| ID | Technology category |
|---|---|
| T1 | Machine Learning & AI Algorithms |
| T2 | Computer Vision |
| T3 | Natural Language Processing |
| T4 | Speech & Audio Intelligence |
| T5 | Robotics & Autonomous Systems |
| T6 | AI Applications & Hardware |

This taxonomy is a project-specific analytical structure. It is not an official OECD or WIPO taxonomy.

### 6.2 Mapping methodology

Technology mapping uses CPC evidence and supporting title or abstract terminology.

Mapping relationships are distinguished as:

- **DIRECT:** The CPC group has a clear relationship with the category.
- **CONTEXTUAL:** The CPC group is broader and requires supporting patent-text evidence.
- **MULTI-CATEGORY:** A family has valid evidence for more than one category.
- **REVIEW:** Available evidence is insufficient for an automatic assignment.

Only AI-identified families enter the primary technology mapping process.

### 6.3 Fractional counting

Where a family is assigned to multiple categories, its contribution is divided equally across its assigned categories.

For a family assigned to \(m\) categories, the contribution to each category is:

\[
\text{Contribution} = \frac{1}{m}
\]

This ensures that each assigned family contributes one unit in total, regardless of the number of categories to which it is assigned.

### 6.4 Mapping results

| Mapping status | Families |
|---|---:|
| ASSIGNED | 20 |
| ASSIGNED_WITH_REVIEW | 5 |
| REVIEW only | 3 |
| **Total AI families** | **28** |

Twenty-five families have at least one technology assignment. Three historical families remain pending review.

The three review-only families are excluded from technology distribution calculations until an assignment can be justified.

### 6.5 Mapping limitations

The current pilot is concentrated in automotive and related CPC areas.

T4 and T6 have no assigned families in the resulting distribution. This is not evidence that speech, audio or AI applications and hardware lack innovation. It reflects the limited and biased sample.

The taxonomy is frozen at version 1.0 for the pilot. Further changes should be considered only when supported by a clearly documented methodological need.

## 7. Indicator Methodology and Results

### 7.1 Annual family activity

Annual activity is calculated using family counts grouped by earliest priority year.

The historical dataset contains 142 families across 13 observed priority years.

| Priority year | AI | NOT_IDENTIFIED | REVIEW | Total families | AI share |
|---:|---:|---:|---:|---:|---:|
| 2002 | 0 | 1 | 0 | 1 | 0.00% |
| 2004 | 0 | 2 | 0 | 2 | 0.00% |
| 2006 | 0 | 1 | 0 | 1 | 0.00% |
| 2009 | 1 | 18 | 1 | 20 | 5.00% |
| 2010 | 0 | 1 | 0 | 1 | 0.00% |
| 2011 | 0 | 6 | 0 | 6 | 0.00% |
| 2012 | 0 | 9 | 0 | 9 | 0.00% |
| 2013 | 0 | 1 | 0 | 1 | 0.00% |
| 2016 | 0 | 0 | 1 | 1 | 0.00% |
| 2019 | 16 | 38 | 15 | 69 | 23.19% |
| 2020 | 3 | 6 | 2 | 11 | 27.27% |
| 2024 | 2 | 2 | 15 | 19 | 10.53% |
| 2025 | 1 | 0 | 0 | 1 | 100.00% |
| **Total** | **23** | **85** | **34** | **142** | |

The annual AI share is calculated as:

\[
\text{AI Share}_y =
\frac{\text{AI families}_y}
{\text{All families}_y}
\times 100
\]

The 100% AI share in 2025 represents one family only and must not be interpreted as a strong signal of AI innovation growth.

The concentration of observations in 2019 and the gaps between observed years limit trend interpretation.

### 7.2 Growth indicator

Growth calculations were connected to the actual historical v2 family dataset.

The all-family growth-readiness audit identified:

- 13 distinct observed years.
- 6 consecutive year-to-year pairs.
- Discontinuous annual coverage across 2000–2025.

The AI-specific growth calculation identified five observed years:

| Year | AI families |
|---:|---:|
| 2009 | 1 |
| 2019 | 16 |
| 2020 | 3 |
| 2024 | 2 |
| 2025 | 1 |

Only two consecutive AI-family year pairs are available.

| Period | Change | YoY growth |
|---|---:|---:|
| 2019–2020 | 16 to 3 | -81.25% |
| 2024–2025 | 2 to 1 | -50.00% |

These values describe the selected pilot sample only. They do not demonstrate a decline in global AI innovation.

A three-year moving average could not be calculated because no three consecutive AI-observation years are available.

**Pilot decision:** Retain the growth calculations as diagnostics, but do not use them to produce a final growth score.

Missing years must remain unobserved. They must not be converted to zero patent activity.

### 7.3 Recent activity

The recent activity prototype compares two three-year windows:

- Previous period: 2020–2022.
- Recent period: 2023–2025.

The actual AI-family observation coverage is:

| Period | Expected years | Observed years | Coverage |
|---|---:|---:|---:|
| 2020–2022 | 3 | 1 | 33.33% |
| 2023–2025 | 3 | 2 | 66.67% |

Neither window has complete annual coverage.

Consequently, the recent activity ratio and percentage change are not calculated.

**Pilot decision:** Defer recent activity scoring until the expanded dataset supports comparable observation windows.

### 7.4 Diversification

Diversification measures how assigned AI patent families are distributed across the six technology categories.

The pilot calculates:

**Herfindahl–Hirschman Index (HHI)**

\[
HHI = \sum_{i=1}^{n} p_i^2
\]

A higher HHI indicates greater concentration.

**Shannon entropy**

\[
H = -\sum_{i=1}^{n} p_i \ln(p_i)
\]

A higher entropy indicates greater diversity.

**Normalised entropy**

\[
H_{\text{norm}} =
\frac{H}{\ln(n)}
\]

For this project, \(n=6\), corresponding to the six approved technology categories.

A higher normalised entropy indicates a more even distribution across the taxonomy.

#### Historical cohort

| Technology | Fractional families |
|---|---:|
| T1 – Machine Learning & AI Algorithms | 4.0 |
| T2 – Computer Vision | 1.5 |
| T3 – Natural Language Processing | 0 |
| T4 – Speech & Audio Intelligence | 0 |
| T5 – Robotics & Autonomous Systems | 14.5 |
| T6 – AI Applications & Hardware | 0 |
| **Total** | **20.0** |

#### Provisional 2026 cohort

| Technology | Fractional families |
|---|---:|
| T1 – Machine Learning & AI Algorithms | 4.5 |
| T2 – Computer Vision | 0 |
| T3 – Natural Language Processing | 0.5 |
| T4 – Speech & Audio Intelligence | 0 |
| T5 – Robotics & Autonomous Systems | 0 |
| T6 – AI Applications & Hardware | 0 |
| **Total** | **5.0** |

#### Diversification metrics

| Metric | Historical | Provisional 2026 |
|---|---:|---:|
| Assigned families | 20 | 5 |
| Review-only families | 3 | 0 |
| HHI | 0.5712 | 0.8200 |
| Shannon entropy | 0.7493 | 0.3251 |
| Normalised entropy | 0.4182 | 0.1814 |

The historical assigned-family distribution is concentrated in T5. The provisional cohort is concentrated in T1.

These metrics apply only to families with technology assignments. They do not represent the complete set of AI-identified families.

The provisional 2026 result is based on five families and should be treated as exploratory, not as a reliable comparison with the historical cohort.

**Pilot decision:** Retain diversification as a descriptive indicator for the mapped pilot subset. Do not interpret the results as global technology concentration or diversity.

### 7.5 Citation impact

The existing citation impact and citation normalisation scripts are synthetic methodology prototypes.

The current v2 family-level dataset contains no forward citation counts, backward citation counts or citation dates.

Consequently, the following cannot currently be calculated from the actual pilot data:

- Forward citation impact.
- Citation impact by technology.
- Citation-window-based comparisons.
- Citation-normalised impact.
- Five-year citation impact.

**Pilot decision:** Defer citation impact until suitable citation data becomes available.

Citation counts should eventually be compared using consistent citation windows and appropriate technology/year cohorts to reduce age-related bias.

## 8. Consolidated Indicator Assessment

| Indicator | Implemented with actual data? | Pilot result | Decision |
|---|---|---|---|
| Annual activity | Yes | Calculated | Retain |
| Growth | Yes | Sparse annual coverage | Defer scoring |
| Recent activity | Yes | Incomplete comparison windows | Defer scoring |
| Diversification | Yes | Calculated for assigned families | Retain descriptively |
| Citation impact | No | Citation data unavailable | Defer |

The current pilot supports a limited set of descriptive measurements, but not a complete composite innovation momentum score.

A missing or unsupported indicator must not be assigned an arbitrary value merely to produce a final score.

## 9. Data Quality and Methodological Limitations

The main limitations are:

1. **Sampling bias:** The pilot is based on selected OPS queries and a limited DOCDB sample, with substantial automotive-related representation.
2. **Incomplete annual coverage:** Observed years are discontinuous, limiting growth and recent activity analysis.
3. **Geographical coverage:** The pilot does not provide balanced coverage across patent authorities.
4. **Classification uncertainty:** AI-related records may remain under REVIEW or may not be identified because of limited text evidence.
5. **Language limitations:** English-based keyword matching may miss relevant non-English records.
6. **Technology mapping uncertainty:** Contextual CPC mappings require supporting evidence, and three historical families remain unassigned pending review.
7. **Citation data absence:** Citation-based impact cannot be measured using the current family dataset.
8. **Small sample size:** Some technology categories and annual cohorts contain very few observations.
9. **Recent-year incompleteness:** The provisional 2026 cohort is subject to publication lag and incomplete coverage.

The current results should not be used to rank global AI technologies, estimate global market leadership or claim changes in worldwide innovation momentum.

## 10. Requirements for the Expanded Dataset

The next data-development phase should prioritise:

### 10.1 Coverage

- Broader and more balanced patent-authority coverage.
- More consistent annual observations.
- Clear documentation of authority/year gaps.
- Appropriate treatment of recent publication years.

### 10.2 Patent-family quality

- Reliable family identifiers.
- Family-level deduplication across authorities and publication types.
- Preservation of publication-level source records.
- Consistent date handling and family cohort definitions.

### 10.3 AI identification and technology mapping

- Continued use of a documented AI identification methodology.
- Validation of worldwide application of the OECD-based approach.
- Better multilingual evidence handling where feasible.
- Consistent application of the frozen six-category taxonomy.
- Review of unresolved mappings using explicit evidence.

### 10.4 Citation information

- Forward citation counts.
- Citation publication dates.
- Citation relationships or source records.
- Consistent citation observation windows.
- Sufficiently mature cohorts for meaningful comparison.

### 10.5 Reproducibility

- Source and retrieval timestamps.
- Versioned raw and derived datasets.
- Reproducible processing scripts.
- Documented definitions and calculation rules.
- Data licensing and redistribution checks before larger-scale acquisition.

## 11. Pilot Closure and Next Development Phase

The v2 pilot has established the following processing stages:

1. Publication data consolidation.
2. OECD-based AI classification.
3. Patent-family aggregation.
4. Six-category technology mapping.
5. Annual activity calculation.
6. Growth and recent activity coverage audits.
7. Fractional technology distribution and diversification calculations.
8. Citation indicator feasibility assessment.

The pilot has also identified the data limitations that prevent a complete scoring model.

### Pilot closure decisions

- Freeze the current v2 pilot dataset and taxonomy.
- Preserve existing scripts and generated outputs.
- Retain calculated descriptive results with their limitations.
- Do not manufacture growth or recent activity scores.
- Defer citation scoring.
- Do not claim global representativeness.
- Avoid further acquisition and experimental scoring during pilot closure.

### Next development phase

When an expanded dataset is available, the project can revisit growth, recent activity and citation impact, validate the indicators against broader coverage, and then assess whether a composite momentum score is methodologically justified.

## 12. Conclusion

PIMS v2 demonstrates that a patent-based AI innovation measurement workflow can be implemented from publication-level acquisition through family aggregation, AI identification, technology mapping and selected indicator calculations.

The pilot's main contribution is the establishment of a traceable and reproducible analytical foundation, together with an explicit assessment of what the available data can and cannot support.

Diversification can currently be described for the mapped pilot subset. Growth and recent activity require better annual coverage, while citation impact requires additional citation information.

The next priority is not to force a complete score from the pilot. It is to expand data quality and coverage so that future momentum measurements are meaningful, comparable and defensible.

**Final status: PIMS v2 pilot methodology and processing workflow established; global innovation momentum scoring remains pending expanded dataset validation.**