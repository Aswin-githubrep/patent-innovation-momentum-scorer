"""UMAP + HDBSCAN patent clustering with cluster-level TF-IDF keywords."""
from pathlib import Path
import argparse, json
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[2]
EMB = ROOT / "data/embeddings/pims_patent_embeddings.npy"
MAN = ROOT / "data/embeddings/pims_embedding_manifest.csv"
CORPUS = ROOT / "data/interim/pims_nlp_cleaned.csv"
OUT = ROOT / "data/clusters"

def load_inputs(emb_path=EMB, manifest_path=MAN, corpus_path=CORPUS):
    for f in (emb_path, manifest_path, corpus_path):
        if not f.exists():
            raise FileNotFoundError(f"Required input not found: {f}")
    x = np.load(emb_path).astype(np.float32, copy=False)
    m = pd.read_csv(manifest_path, dtype={"family_id": str, "publication_number": str})
    c = pd.read_csv(corpus_path, dtype={"family_id": str, "publication_number": str})
    if x.ndim != 2 or len(m) != len(x):
        raise ValueError("Embedding matrix and manifest row counts do not match")
    if m["family_id"].astype(str).tolist() != c["family_id"].astype(str).tolist():
        raise ValueError("Manifest and cleaned corpus family order does not match")
    if not np.isfinite(x).all():
        raise ValueError("Embedding matrix contains non-finite values")
    m["document_text"] = c["document_text"].fillna("").astype(str).values
    return x, m

def cluster_embeddings(x, min_cluster_size=20, min_samples=5, random_state=42):
    if x.ndim != 2 or len(x) < 3:
        raise ValueError("At least three embedding rows are required")
    import umap
    import hdbscan
    reducer = umap.UMAP(n_neighbors=min(15, len(x)-1), n_components=5,
                        min_dist=0.0, metric="cosine", random_state=random_state)
    cluster_space = reducer.fit_transform(x)
    plot_reducer = umap.UMAP(n_neighbors=min(15, len(x)-1), n_components=2,
                             min_dist=0.1, metric="cosine", random_state=random_state)
    coords = plot_reducer.fit_transform(x)
    model = hdbscan.HDBSCAN(min_cluster_size=min_cluster_size,
                            min_samples=min_samples, metric="euclidean",
                            cluster_selection_method="eom")
    return coords, model.fit_predict(cluster_space)

def cluster_keywords(documents, labels, top_n=8):
    if top_n < 1:
        raise ValueError("top_n must be at least 1")
    labels = np.asarray(labels)
    result = {}
    for cid in sorted(set(labels.tolist()) - {-1}):
        docs = [documents[i] for i in np.where(labels == cid)[0]]
        try:
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1,2),
                                  max_features=5000, min_df=1, max_df=0.95)
            mat = vec.fit_transform(docs)
            scores = np.asarray(mat.mean(axis=0)).ravel()
            terms = vec.get_feature_names_out()
            best = np.argsort(-scores, kind="stable")[:top_n]
            result[int(cid)] = [str(terms[i]) for i in best if scores[i] > 0]
        except ValueError:
            result[int(cid)] = []
    return result

def run(min_cluster_size=20, min_samples=5):
    x, data = load_inputs()
    coords, labels = cluster_embeddings(x, min_cluster_size, min_samples)
    data["umap_x"], data["umap_y"], data["cluster_id"] = coords[:,0], coords[:,1], labels
    kws = cluster_keywords(data["document_text"].tolist(), labels)
    data["cluster_keywords"] = data["cluster_id"].map(
        lambda c: " | ".join(kws.get(int(c), [])) if int(c) != -1 else "noise")
    OUT.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUT/"pims_patent_clusters.csv", index=False, encoding="utf-8-sig")
    summary = data.groupby("cluster_id").agg(
        document_count=("family_id","count"), year_min=("family_year","min"),
        year_max=("family_year","max"), cluster_keywords=("cluster_keywords","first")
    ).reset_index()
    summary.to_csv(OUT/"pims_cluster_summary.csv", index=False, encoding="utf-8-sig")
    meta = {"documents":len(data), "clusters_excluding_noise":len(set(labels)-{-1}),
            "noise_documents":int(np.sum(labels == -1)),
            "min_cluster_size":min_cluster_size, "min_samples":min_samples,
            "umap_metric":"cosine", "hdbscan_metric":"euclidean",
            "random_state":42, "keyword_method":"cluster-level TF-IDF"}
    (OUT/"pims_clustering_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("Clustering completed.")
    print(f"Documents: {len(data):,}")
    print(f"Clusters (excluding noise): {meta['clusters_excluding_noise']}")
    print(f"Noise documents: {meta['noise_documents']}")
    print(f"Outputs: {OUT}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-cluster-size", type=int, default=20)
    parser.add_argument("--min-samples", type=int, default=5)
    a = parser.parse_args()
    run(a.min_cluster_size, a.min_samples)

if __name__ == "__main__":
    main()
