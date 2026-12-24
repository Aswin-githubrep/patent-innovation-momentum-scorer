
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import umap
import hdbscan


from src.nlp.cluster_patents import load_inputs
from src.nlp.validate_clusters import (
    classify_sample,
    calculate_purity,
    calculate_majority_baseline,
    calculate_label_agreement,
)


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "clusters"

MIN_CLUSTER_SIZES = [10, 20, 40]
MIN_SAMPLES = 5
RANDOM_STATE = 42


def main() -> None:
    print("Loading existing embeddings and manifest...")
    x, data = load_inputs()

    print(f"Embedding shape: {x.shape}")

    # Generate the 5D UMAP projection exactly once.
    print("\nGenerating shared 5D UMAP projection...")

    reducer = umap.UMAP(
        n_neighbors=min(15, len(x) - 1),
        n_components=5,
        min_dist=0.0,
        metric="cosine",
        random_state=RANDOM_STATE,
    )

    cluster_space = reducer.fit_transform(x)

    print("Shared UMAP projection completed.")
    print("Projection shape:", cluster_space.shape)

    # Reuse the same taxonomy assignments for all experiments.
    print("\nLoading T1-T6 family assignments...")
    families = classify_sample()

    families["family_id"] = (
        families["family_id"].astype(str).str.strip()
    )
    data["family_id"] = data["family_id"].astype(str).str.strip()

    if data["family_id"].duplicated().any():
        raise ValueError("Duplicate family IDs in clustering manifest.")

    if set(data["family_id"]) != set(families["family_id"]):
        raise ValueError("Family IDs do not match taxonomy assignments.")

    base = data[["family_id", "family_year"]].merge(
        families[["family_id", "technology_ids_list",
                  "technology_mapping_status"]],
        on="family_id",
        how="inner",
        validate="one_to_one",
    )

    summaries = []
    cluster_details = []

    for size in MIN_CLUSTER_SIZES:
        print(f"\nRunning HDBSCAN: min_cluster_size={size}")

        model = hdbscan.HDBSCAN(
            min_cluster_size=size,
            min_samples=MIN_SAMPLES,
            metric="euclidean",
            cluster_selection_method="eom",
        )

        labels = model.fit_predict(cluster_space)

        result = base.copy()
        result["cluster_id"] = labels

        non_noise = result[result["cluster_id"] != -1]
        assigned_mask = non_noise["technology_ids_list"].map(len) > 0
        assigned_non_noise = non_noise[assigned_mask]

        cluster_count = len(set(labels) - {-1})
        noise_count = int(np.sum(labels == -1))

        # Purity and cluster-level mapping coverage.
        purity_df, purity_summary = calculate_purity(result)

        # Agreement metrics on single-label, non-noise families.
        label_agreement = calculate_label_agreement(result)

        # Majority-category reference on assigned, non-noise families.
        majority_baseline = calculate_majority_baseline(result)

        summary = {
            "min_cluster_size": size,
            "min_samples": MIN_SAMPLES,
            "documents": len(result),
            "clusters_excluding_noise": cluster_count,
            "clustered_families": len(non_noise),
            "noise_families": noise_count,
            "noise_percentage": noise_count / len(result) * 100,
            "assigned_non_noise_families": len(assigned_non_noise),
            "taxonomy_coverage_non_noise": (
                len(assigned_non_noise) / len(non_noise) * 100
                if len(non_noise) else 0
            ),
            "weighted_purity": purity_summary["weighted_purity"],
            "purity_clusters_evaluated": (
                purity_summary["clusters_evaluated"]
            ),
            "ari_single_label_non_noise": label_agreement["ari"],
            "ari_evaluated_families": label_agreement["evaluated_families"],
            "homogeneity_single_label_non_noise": label_agreement["homogeneity"],
            "completeness_single_label_non_noise": label_agreement["completeness"],
            **majority_baseline,
        }

        summaries.append(summary)

        if not purity_df.empty:
            purity_df.insert(0, "min_cluster_size", size)
            cluster_details.append(purity_df)

        print(json.dumps(summary, indent=2))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_df = pd.DataFrame(summaries)
    summary_df.to_csv(
        OUTPUT_DIR / "pims_cluster_sensitivity_summary.csv",
        index=False,
    )

    if cluster_details:
        pd.concat(
            cluster_details,
            ignore_index=True,
        ).to_csv(
            OUTPUT_DIR / "pims_cluster_sensitivity_details.csv",
            index=False,
        )

    metadata = {
        "experiment": "HDBSCAN min_cluster_size sensitivity",
        "documents": len(x),
        "embedding_dimensions": int(x.shape[1]),
        "umap": {
            "projection_dimensions": 5,
            "n_neighbors": min(15, len(x) - 1),
            "min_dist": 0.0,
            "metric": "cosine",
            "random_state": RANDOM_STATE,
            "fit_count": 1,
        },
        "hdbscan": {
            "min_cluster_sizes": MIN_CLUSTER_SIZES,
            "min_samples": MIN_SAMPLES,
            "metric": "euclidean",
            "cluster_selection_method": "eom",
        },
    }

    (OUTPUT_DIR / "pims_cluster_sensitivity_metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    print("\n========== SENSITIVITY EXPERIMENT COMPLETE ==========")
    print(summary_df.to_string(index=False))
    print("\nOutputs saved under:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
