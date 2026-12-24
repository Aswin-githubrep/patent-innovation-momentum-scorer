from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

st.set_page_config(page_title="Patent Innovation Momentum Scorer", page_icon="📈", layout="wide")

@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    path = DATA / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)

score = load_csv("pims_final_scorecard.csv")
annual = load_csv("pims_annual_technology_activity.csv")
diversification = load_csv("pims_diversification_metrics.csv")
confidence = load_csv("pims_technology_confidence.csv")
family = load_csv("pims_annual_family_activity.csv")

st.title("Patent Innovation Momentum Scorer")
st.caption("PIMS · AI patent technology trends · 2000–2025 · BigQuery-derived analytical snapshot")

st.warning(
    "Research prototype / provisional release. Scores are relative percentiles based on two "
    "growth indicators only. Citation impact is unavailable and excluded. The source and mapping "
    "coverage are incomplete; these results are not a census of worldwide AI innovation. "
    "The 2024–2025 cohorts are provisional and may be incomplete due to publication and family lag."
)

if score.empty or annual.empty:
    st.error("Required processed CSVs are missing. See the README for the expected files.")
    st.stop()

latest_year = int(annual["priority_year"].max())
eligible = score.dropna(subset=["provisional_momentum_score"]).copy()
ranked = eligible.sort_values("provisional_momentum_score", ascending=False)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Technology areas", f"{score['technology_id'].nunique()}")
c2.metric("Scored areas", f"{len(eligible)}")
c3.metric("Annual observations", f"{len(annual):,}")
c4.metric("Latest cohort", str(latest_year), help="Recent cohorts may be incomplete.")

st.subheader("Technology momentum scorecard")
view_cols = ["technology_id", "technology", "provisional_momentum_score", "cagr_pct",
             "recent_activity_change_pct", "assigned_families", "confidence_status", "score_status"]
view = score[view_cols].copy()
view = view.rename(columns={
    "technology_id": "ID", "technology": "Technology", "provisional_momentum_score": "Relative score (0–100)",
    "cagr_pct": "CAGR (%)", "recent_activity_change_pct": "Recent activity change (%)",
    "assigned_families": "Assigned families", "confidence_status": "Mapping confidence", "score_status": "Score status"
})

# Format display values only; the source scorecard remains unchanged.
for column in ["Relative score (0–100)", "CAGR (%)", "Recent activity change (%)"]:
    view[column] = view[column].map(lambda value: f"{value:.1f}" if pd.notna(value) else "—")
view["Assigned families"] = view["Assigned families"].map(
    lambda value: f"{int(value):,}" if pd.notna(value) else "—"
)
for column in ["Mapping confidence", "Score status"]:
    view[column] = view[column].map(
        lambda value: str(value).replace("_", " ").title() if pd.notna(value) else "—"
    )
st.dataframe(view, width="stretch", hide_index=True)

if not ranked.empty:
    fig = px.bar(
        ranked,
        x="provisional_momentum_score",
        y="technology",
        orientation="h",
        color="confidence_status",
        text="provisional_momentum_score",
        labels={
            "provisional_momentum_score": "Relative percentile score",
            "technology": "Technology",
            "confidence_status": "Mapping confidence"
        },
        title="Relative momentum ranking (eligible categories only)"
    )

    fig.update_traces(
        texttemplate="%{text:.0f}",
        textposition="outside"
    )

    fig.update_layout(
        xaxis_range=[0, 110],
        legend_title_text=""
    )

    fig.update_yaxes(
        categoryorder="array",
        categoryarray=ranked["technology"].tolist(),
        autorange="reversed"
    )

    st.plotly_chart(fig, width="stretch")

st.subheader("Annual technology activity")

# Identify technologies with at least one recorded activity measure
activity_totals = (
    annual.groupby("technology_id")[
        ["fractional_families", "distinct_families", "publications"]
    ]
    .sum()
    .sum(axis=1)
)

active_technology_ids = activity_totals[
    activity_totals > 0
].index

tech_options = (
    annual[annual["technology_id"].isin(active_technology_ids)]
    [["technology_id", "technology"]]
    .drop_duplicates()
    .sort_values("technology_id")
)

st.info(
    "T6 (AI Applications & Hardware) has no mapped families "
    "in the current taxonomy implementation. Its absence from "
    "this activity selector reflects insufficient mapped evidence, "
    "not an absence of real-world innovation."
)

selected = st.multiselect(
    "Select technology areas",
    tech_options["technology"].tolist(),
    default=tech_options["technology"].tolist()
)

trend = annual[annual["technology"].isin(selected)].copy()

metric_labels = {
    "fractional_families": "Fractional families",
    "distinct_families": "Distinct families",
    "publications": "Publications",
}
metric = st.radio(
    "Activity measure",
    list(metric_labels),
    format_func=lambda value: metric_labels[value],
    horizontal=True
)
metric_label = metric_labels[metric]
fig = px.line(trend, x="priority_year", y=metric, color="technology", markers=False,
              labels={"priority_year": "Priority year", metric: metric_label, "technology": "Technology"},
              title=f"Annual activity by technology — {metric_label}")
st.plotly_chart(fig, width="stretch")
st.caption("2024–2025 are incomplete due to publication lag.")
st.caption("Fractional family counts allocate each multi-category family equally across its assigned categories.")

left, right = st.columns(2)
with left:
    st.subheader("AI technology diversification")
    if not diversification.empty:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=diversification["priority_year"], y=diversification["hhi"], name="HHI", mode="lines"))
        fig.update_layout(xaxis_title="Priority year", yaxis_title="HHI", title="Technology concentration (HHI)")
        st.plotly_chart(fig, width="stretch")
        fig2 = px.line(diversification, x="priority_year", y="normalized_entropy", markers=True,
                       labels={"priority_year": "Priority year", "normalized_entropy": "Normalized Shannon entropy"},
                       title="Normalized Shannon entropy")
        st.plotly_chart(fig2, width="stretch")
    else:
        st.info("Diversification data not found.")
with right:
    st.subheader("Mapping confidence and coverage")

    if not confidence.empty:
        conf_view = confidence.copy()

        if "review_rate_pct" in conf_view.columns:
            conf_view["review_rate_pct"] = conf_view[
                "review_rate_pct"
            ].map(
                lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A"
            )

        conf_cols = [
            c for c in [
                "technology_id",
                "technology",
                "assigned_families",
                "review_assignments",
                "review_rate_pct",
                "confidence_status"
            ] if c in conf_view.columns
        ]
        conf_view = conf_view.rename(columns={
            "technology_id": "ID",
            "technology": "Technology",
            "assigned_families": "Assigned families",
            "review_assignments": "Review assignment rows",
            "review_rate_pct": "Review rate (%)",
            "confidence_status": "Mapping confidence",
        })
        for column in ["Assigned families", "Review assignment rows"]:
            if column in conf_view.columns:
                conf_view[column] = conf_view[column].map(
                    lambda value: f"{int(value):,}" if pd.notna(value) else "—"
                )
        if "Mapping confidence" in conf_view.columns:
            conf_view["Mapping confidence"] = conf_view["Mapping confidence"].map(
                lambda value: str(value).replace("_", " ").title() if pd.notna(value) else "—"
            )
        display_cols = [
            {"technology_id": "ID", "technology": "Technology", "assigned_families": "Assigned families",
             "review_assignments": "Review assignment rows", "review_rate_pct": "Review rate (%)",
             "confidence_status": "Mapping confidence"}[column]
            for column in conf_cols
        ]

        st.dataframe(
            conf_view[display_cols],
            width="stretch",
            hide_index=True
        )

        st.caption(
            "Review rate is calculated over mapping-assignment rows "
            "in the BigQuery output, not unique publications. "
            "A family can have multiple CPC mapping assignments."
        )
    else:
        st.info("Confidence data not found.")

if not family.empty:
    st.subheader("Candidate AI family activity (overall)")
    fig = px.bar(family, x="priority_year", y="patent_families", labels={"priority_year": "Priority year", "patent_families": "Candidate AI families"})
    st.plotly_chart(fig, width="stretch")
    st.caption("This is the candidate-family series from the BigQuery extraction; it is not the same as the mapped technology-family series.")

with st.expander("Methodology, caveats and interpretation"):
    st.markdown("""
    - **Source:** Google Patents Public Data on BigQuery, `patents.publications`; extracted publication-date cohorts 2000–2025.
    - **AI identification:** OECD 2025-inspired CPC and keyword approach. The OECD methodology was developed using PCT data; worldwide application requires local coverage and language validation.
    - **Technology taxonomy:** project-specific six-category taxonomy (T1–T6), not an official OECD/WIPO taxonomy.
    - **Counting:** patent families are counted using family IDs; families assigned to multiple categories receive fractional weights.
    - **Momentum score:** equal-weight average of cross-category percentile ranks for CAGR and recent-window activity change. Reference windows are 2014–2018 and 2019–2023. It is a relative ranking within this dataset, not an absolute quality or innovation score.
    - **Citation impact:** unavailable in the saved candidate table and excluded from the score. Do not interpret the score as citation-adjusted.
    - **Coverage:** T6 has no assignments in the current mapping output; this means insufficient mapped evidence, not zero real-world innovation. NLP and Robotics have high review rates.
    - **Recent cohorts:** 2024–2025 may be incomplete due to publication/family maturation and should not be read as evidence of decline.
    - **Confidence:** classification/mapping confidence is distinct from statistical representativeness and source coverage.
    """)

st.caption("PIMS research prototype · Snapshot files in data/processed · See docs/ for methodology and limitations.")


# ---------------------------------------------------------------------------
# NLP patent discovery: semantic clustering
# ---------------------------------------------------------------------------
CLUSTER_DATA = ROOT / "data" / "clusters"

@st.cache_data
def load_cluster_outputs():
    """Load cached UMAP coordinates and HDBSCAN cluster metadata."""
    points_path = CLUSTER_DATA / "pims_patent_clusters.csv"
    summary_path = CLUSTER_DATA / "pims_cluster_summary.csv"
    if not points_path.exists() or not summary_path.exists():
        return pd.DataFrame(), pd.DataFrame()
    points = pd.read_csv(points_path, dtype={"family_id": str, "publication_number": str})
    summary = pd.read_csv(summary_path)
    required_points = {
        "publication_number", "family_id", "family_year", "document_text",
        "umap_x", "umap_y", "cluster_id", "cluster_keywords"
    }
    required_summary = {"cluster_id", "document_count", "year_min", "year_max", "cluster_keywords"}
    if required_points - set(points.columns):
        raise ValueError(f"Cluster file is missing columns: {sorted(required_points - set(points.columns))}")
    if required_summary - set(summary.columns):
        raise ValueError(f"Cluster summary is missing columns: {sorted(required_summary - set(summary.columns))}")
    points["cluster_id"] = pd.to_numeric(points["cluster_id"], errors="raise").astype(int)
    points["family_year"] = pd.to_numeric(points["family_year"], errors="coerce")
    points["umap_x"] = pd.to_numeric(points["umap_x"], errors="coerce")
    points["umap_y"] = pd.to_numeric(points["umap_y"], errors="coerce")
    points = points.dropna(subset=["umap_x", "umap_y", "cluster_id"])
    return points, summary

st.divider()
st.header("NLP patent discovery")
st.caption(
    "Semantic clustering of a reproducible 5,200-family sample using "
    "Sentence Transformers, UMAP, HDBSCAN and cluster-level TF-IDF."
)

try:
    cluster_points, cluster_summary = load_cluster_outputs()
except Exception as exc:
    cluster_points, cluster_summary = pd.DataFrame(), pd.DataFrame()
    st.error(f"Could not load NLP clustering outputs: {exc}")

if cluster_points.empty or cluster_summary.empty:
    st.info(
        "NLP clustering outputs were not found. Run the clustering workflow "
        "to create the files under data/clusters/."
    )
else:
    clustered_points = cluster_points[cluster_points["cluster_id"] != -1]
    noise_count = int((cluster_points["cluster_id"] == -1).sum())
    cluster_count = int(clustered_points["cluster_id"].nunique())
    assigned_count = len(clustered_points)

    n1, n2, n3, n4 = st.columns(4)
    n1.metric("Patent families in sample", f"{len(cluster_points):,}")
    n2.metric("Semantic clusters", f"{cluster_count:,}")
    n3.metric(
        f"Assigned to clusters ({assigned_count / len(cluster_points):.1%})",
        f"{assigned_count:,}"
    )
    n4.metric(
        f"HDBSCAN noise ({noise_count / len(cluster_points):.1%})",
        f"{noise_count:,}"
    )

    st.caption(
        "The NLP workflow uses a year-balanced sample, not the full BigQuery corpus. "
        "Cluster counts and shares describe this sample only; they are not estimates "
        "of worldwide patent technology prevalence."
    )

    cluster_summary_view = cluster_summary[cluster_summary["cluster_id"] != -1].copy()
    cluster_summary_view["cluster_label"] = cluster_summary_view.apply(
        lambda row: f"Cluster {int(row['cluster_id'])} — {str(row['cluster_keywords'])[:75]}",
        axis=1
    )
    cluster_summary_view = cluster_summary_view.sort_values("document_count", ascending=False)

    left, right = st.columns([1, 2])
    with left:
        st.subheader("Cluster profile")
        st.dataframe(
            cluster_summary_view[
                ["cluster_id", "document_count", "year_min", "year_max", "cluster_keywords"]
            ].rename(columns={
                "cluster_id": "Cluster",
                "document_count": "Families",
                "year_min": "First year",
                "year_max": "Last year",
                "cluster_keywords": "TF-IDF keywords"
            }),
            width="stretch",
            hide_index=True,
            height=360
        )

    with right:
        st.subheader("2D UMAP cluster map")
        st.caption(
            "Each point represents one patent family. Nearby points in this 2D projection "
            "can have related text, but the map is an exploratory visualization—not a "
            "quantitative measure of patent similarity."
        )
        show_noise = st.checkbox("Include HDBSCAN noise points", value=False)
        plot_data = cluster_points if show_noise else clustered_points

        cluster_choices = ["All displayed families"] + [
            f"Cluster {int(row.cluster_id)}" for row in cluster_summary_view.itertuples()
        ]
        selected_cluster = st.selectbox("Focus on a cluster", cluster_choices)
        if selected_cluster != "All displayed families":
            selected_id = int(selected_cluster.split()[-1])
            plot_data = plot_data[plot_data["cluster_id"] == selected_id]

        if not plot_data.empty:
            fig_cluster = px.scatter(
                plot_data,
                x="umap_x",
                y="umap_y",
                color="cluster_id",
                hover_name="publication_number",
                hover_data={
                    "family_id": True,
                    "family_year": True,
                    "cluster_id": True,
                    "cluster_keywords": True,
                    "umap_x": False,
                    "umap_y": False
                },
                color_continuous_scale="Turbo",
                labels={
                    "umap_x": "UMAP dimension 1",
                    "umap_y": "UMAP dimension 2",
                    "cluster_id": "Cluster ID"
                },
                title="Patent-family semantic clusters"
            )
            fig_cluster.update_traces(marker={"size": 6, "opacity": 0.75})
            fig_cluster.update_layout(height=600, coloraxis_colorbar={"title": "Cluster ID"})
            st.plotly_chart(fig_cluster, width="stretch")
        else:
            st.info("No patent families match this selection.")

    st.subheader("Inspect patents in a cluster")
    available_ids = sorted(int(x) for x in clustered_points["cluster_id"].unique())
    inspect_id = st.selectbox(
        "Choose a cluster to inspect",
        available_ids,
        format_func=lambda cid: (
            f"Cluster {cid} — "
            + str(cluster_summary.loc[cluster_summary["cluster_id"] == cid, "cluster_keywords"].iloc[0])
        )
    )
    selected_rows = cluster_points[cluster_points["cluster_id"] == inspect_id].copy()
    keywords = str(selected_rows["cluster_keywords"].iloc[0])
    st.markdown(f"**Cluster {inspect_id} keywords:** {keywords}")
    st.caption(
        "The records below are examples from the selected cluster, ordered by publication year. "
        "They are not manually validated labels or a ranked list of the most representative patents."
    )
    selected_rows["document_preview"] = (
        selected_rows["document_text"].fillna("").astype(str).str.slice(0, 420)
    )
    patent_examples = selected_rows[
        ["publication_number", "family_id", "family_year", "document_preview"]
    ].sort_values(["family_year", "publication_number"]).head(10)

    st.dataframe(
        patent_examples.rename(columns={
            "publication_number": "Publication",
            "family_id": "Family ID",
            "family_year": "Family year",
            "document_preview": "Title / abstract preview"
        }),
        width="stretch",
        hide_index=True
    )
