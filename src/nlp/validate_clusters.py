
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    adjusted_rand_score,
    homogeneity_score,
    completeness_score,
)

from src.processing.map_ai_technologies import (
    load_mapping,
    compile_evidence_terms,
    classify_publication,
    aggregate_families,
)


ROOT = Path(__file__).resolve().parents[2]

SAMPLE_FILE = ROOT / "data/raw/pims_nlp_sample.csv"
CLUSTER_FILE = ROOT / "data/clusters/pims_patent_clusters.csv"
MAPPING_FILE = (
    ROOT / "data/reference/ai_patent_reference_v2/"
    "cpc_technology_mapping.csv"
)
EVIDENCE_FILE = (
    ROOT / "data/reference/ai_patent_reference_v2/"
    "technology_evidence_terms.csv"
)
OUTPUT_DIR = ROOT / "data/clusters"

TECHNOLOGIES = [f"T{i}" for i in range(1, 7)]


def parse_sample_cpc(value: str) -> list[str]:
    """Parse the sample's bracketed, unquoted CPC format."""
    raw = str(value).strip()

    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]

    return [
        code.strip().strip("'\"")
        for code in raw.split(",")
        if code.strip()
    ]


def classify_sample() -> pd.DataFrame:
    sample = pd.read_csv(
        SAMPLE_FILE, dtype=str, keep_default_na=False
    )

    required = {
        "family_id", "publication_number", "title_text",
        "abstract_text", "cpc_codes",
    }
    missing = required - set(sample.columns)

    if missing:
        raise ValueError(f"Sample missing columns: {sorted(missing)}")

    if sample["family_id"].duplicated().any():
        raise ValueError("Expected one sample record per family.")

    sample = sample.rename(columns={
        "title_text": "title",
        "abstract_text": "abstract",
    })

    # Convert CPC values into the JSON-list format
    # supported by the original mapper.
    sample["cpc_codes"] = sample["cpc_codes"].map(
        lambda x: json.dumps(parse_sample_cpc(x))
    )

    sample["ai_classification_oecd2025"] = "AI"

    mapping = load_mapping(MAPPING_FILE)

    evidence_df = pd.read_csv(
        EVIDENCE_FILE, dtype=str
    ).fillna("")

    evidence_patterns = compile_evidence_terms(evidence_df)

    results = sample.apply(
        lambda row: classify_publication(
            row, mapping, evidence_patterns
        ),
        axis=1,
        result_type="expand",
    )

    classified = pd.concat([sample, results], axis=1)

    families, _ = aggregate_families(classified)

    return families



def calculate_purity(
    merged: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    records = []

    non_noise = merged[merged["cluster_id"] != -1]

    for cluster_id, all_group in non_noise.groupby("cluster_id"):
        group = all_group[
            all_group["technology_ids_list"].map(len) > 0
        ]

        total_families = len(all_group)
        assigned_families = len(group)

        membership_counts = {
            tech: sum(
                tech in labels
                for labels in group["technology_ids_list"]
            )
            for tech in TECHNOLOGIES
        }

        total_memberships = sum(membership_counts.values())

        dominant = (
            max(membership_counts, key=membership_counts.get)
            if total_memberships else None
        )

        dominant_count = (
            membership_counts[dominant] if dominant else 0
        )

        purity = (
            dominant_count / total_memberships
            if total_memberships else None
        )

        records.append({
            "cluster_id": int(cluster_id),
            "total_families": total_families,
            "assigned_families": assigned_families,
            "mapping_coverage": (
                assigned_families / total_families
                if total_families else 0
            ),
            "category_memberships": total_memberships,
            "dominant_category": dominant,
            "dominant_category_count": dominant_count,
            "purity": purity,
        })

    metrics = pd.DataFrame(records)

    valid = metrics.dropna(subset=["purity"])

    weighted_purity = None
    if not valid.empty:
        weighted_purity = float(
            (
                valid["purity"] * valid["assigned_families"]
            ).sum() / valid["assigned_families"].sum()
        )

    overall = {
        "weighted_purity": weighted_purity,
        "clusters_evaluated": len(valid),
        "non_noise_families": len(non_noise),
        "assigned_non_noise_families": int(
            non_noise["technology_ids_list"].map(len).gt(0).sum()
        ),
    }

    return metrics, overall

def calculate_majority_baseline(merged: pd.DataFrame) -> dict:
    """Calculate the single-cluster majority-category reference."""
    non_noise = merged[merged["cluster_id"] != -1]

    assigned = non_noise[
        non_noise["technology_ids_list"].map(len) > 0
    ]

    category_counts = {
        tech: sum(
            tech in labels
            for labels in assigned["technology_ids_list"]
        )
        for tech in TECHNOLOGIES
    }

    total_memberships = sum(category_counts.values())

    dominant_category = (
        max(category_counts, key=category_counts.get)
        if total_memberships else None
    )

    baseline = (
        category_counts[dominant_category] / total_memberships
        if total_memberships else None
    )

    return {
        "single_cluster_majority_baseline": baseline,
        "majority_baseline_families": len(assigned),
        "majority_baseline_category_memberships": total_memberships,
        "majority_baseline_category_counts": category_counts,
        "majority_baseline_dominant_category": dominant_category,
    }


def calculate_label_agreement(merged: pd.DataFrame) -> dict:
    """Calculate ARI, homogeneity and completeness on the same population."""
    data = merged[
        (merged["cluster_id"] != -1)
        & (merged["technology_ids_list"].map(len) == 1)
    ].copy()

    if len(data) < 2:
        return {
            "ari": None,
            "homogeneity": None,
            "completeness": None,
            "evaluated_families": len(data),
        }

    true_labels = data["technology_ids_list"].map(
        lambda labels: labels[0]
    )
    predicted_clusters = data["cluster_id"]

    return {
        "ari": float(adjusted_rand_score(
            true_labels, predicted_clusters
        )),
        "homogeneity": float(homogeneity_score(
            true_labels, predicted_clusters
        )),
        "completeness": float(completeness_score(
            true_labels, predicted_clusters
        )),
        "evaluated_families": len(data),
    }

def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Classifying sample using the original T1-T6 mapper...")
    families = classify_sample()

    clusters = pd.read_csv(
        CLUSTER_FILE,
        dtype={"family_id": str},
    )

    # Normalize IDs before comparing or joining.
    families["family_id"] = families["family_id"].astype(str).str.strip()
    clusters["family_id"] = clusters["family_id"].astype(str).str.strip()

    if clusters["family_id"].duplicated().any():
        raise ValueError("Duplicate family IDs in cluster output.")

    sample_ids = set(families["family_id"])
    cluster_ids = set(clusters["family_id"])

    missing_from_clusters = sample_ids - cluster_ids
    missing_from_mapping = cluster_ids - sample_ids

    print("Sample families:", len(sample_ids))
    print("Cluster families:", len(cluster_ids))
    print("Missing from clusters:", len(missing_from_clusters))
    print("Missing from mapping:", len(missing_from_mapping))

    if missing_from_clusters or missing_from_mapping:
        print("Sample IDs missing from clusters:", list(missing_from_clusters)[:10])
        print("Cluster IDs missing from mapping:", list(missing_from_mapping)[:10])
        raise ValueError("Family IDs genuinely differ between datasets.")

    merged = clusters.merge(
        families,
        on="family_id",
        how="inner",
        validate="one_to_one",
    )

    # Mapping coverage
    coverage = (
        merged["technology_mapping_status"]
        .value_counts()
        .rename_axis("mapping_status")
        .reset_index(name="family_count")
    )

    coverage["percentage"] = (
        coverage["family_count"] / len(merged) * 100
    )

    # Category assignment counts, retaining multi-label families.
    category_counts = {
        tech: sum(
            tech in labels
            for labels in merged["technology_ids_list"]
        )
        for tech in TECHNOLOGIES
    }

    # Multi-label distribution
    label_counts = merged["technology_ids_list"].map(len)
    multi_label = (
        label_counts.value_counts()
        .sort_index()
        .rename_axis("number_of_categories")
        .reset_index(name="family_count")
    )

    # Purity: all assigned categories retained.
    cluster_metrics, purity_summary = calculate_purity(merged)

    # Agreement metrics: single-label, non-noise families only.
    label_agreement = calculate_label_agreement(merged)

    # Majority-category reference: all assigned, non-noise families.
    majority_baseline = calculate_majority_baseline(merged)

    summary = {
        "sample_families": len(merged),
        "noise_families": int((merged["cluster_id"] == -1).sum()),
        "assigned_families": int(
            label_counts.gt(0).sum()
        ),
        "review_only_families": int(
            merged["technology_mapping_status"].eq("REVIEW").sum()
        ),
        "unmapped_families": int(
            merged["technology_mapping_status"].eq("UNMAPPED").sum()
        ),
        "single_label_families": int(label_counts.eq(1).sum()),
        "multi_label_families": int(label_counts.gt(1).sum()),
        "category_family_counts": category_counts,
        "cluster_purity": purity_summary,
        "ari_single_label_non_noise": label_agreement["ari"],
        "ari_evaluated_families": label_agreement["evaluated_families"],
        "homogeneity_single_label_non_noise": label_agreement["homogeneity"],
        "completeness_single_label_non_noise": label_agreement["completeness"],
        **majority_baseline,
    }

    coverage.to_csv(
        OUTPUT_DIR / "cluster_validation_coverage.csv",
        index=False,
    )
    multi_label.to_csv(
        OUTPUT_DIR / "cluster_validation_multilabel.csv",
        index=False,
    )
    cluster_metrics.to_csv(
        OUTPUT_DIR / "cluster_validation_purity.csv",
        index=False,
    )
    merged.drop(columns=["technology_ids_list"]).to_csv(
        OUTPUT_DIR / "cluster_validation_family_assignments.csv",
        index=False,
    )

    with open(
        OUTPUT_DIR / "cluster_validation_summary.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(summary, file, indent=2)

    print("\n========== CLUSTER VALIDATION ==========")
    print(json.dumps(summary, indent=2))
    print("\nMapping coverage:")
    print(coverage.to_string(index=False))
    print("\nMulti-label distribution:")
    print(multi_label.to_string(index=False))
    print("\nCluster purity:")
    print(cluster_metrics.to_string(index=False))


if __name__ == "__main__":
    main()
