"""
Project-specific AI technology mapper.

Run from the project root:
    python -m src.processing.map_ai_technologies

This module is deliberately separate from classify_ai_patents.py:
- OECD 2025 AI identification remains unchanged.
- This module assigns AI-identified records to the project's six technology areas.
- CONTEXTUAL CPC mappings require title/abstract evidence.
- English evidence terms are a screening baseline, not a validated multilingual classifier.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = PROJECT_ROOT / "data" / "reference" / "ai_patent_reference_v2"
INPUT_FILE = PROJECT_ROOT / "data" / "interim" / "pilot_patents_ai_classified_v2.csv"
MAPPING_FILE = REFERENCE_DIR / "cpc_technology_mapping.csv"
EVIDENCE_FILE = REFERENCE_DIR / "technology_evidence_terms.csv"
OUTPUT_DIR = PROJECT_ROOT / "data" / "interim"

AI_LABEL_COLUMN = "ai_classification_oecd2025"
MAPPING_VERSION = "taxonomy_v1.0_evidence_v1.0"


def normalize_cpc(value: Any) -> str:
    """Normalize whitespace/case while preserving CPC subgroup notation."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return re.sub(r"\s+", "", str(value)).upper()


def cpc_matches_symbol(symbol: str, mapped_group: str) -> bool:
    """
    A mapped parent group matches its descendants, but not similarly prefixed
    sibling groups. Example: G06F40 matches G06F40/20, not G06F401/00.
    """
    symbol = normalize_cpc(symbol)
    mapped_group = normalize_cpc(mapped_group)
    return bool(
        symbol
        and mapped_group
        and (symbol == mapped_group or symbol.startswith(mapped_group + "/"))
    )


def parse_list_cell(value: Any) -> list[str]:
    """Parse JSON-list or semicolon-separated CSV cells."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]

    raw = str(value).strip()
    if not raw or raw.lower() in {"nan", "none"}:
        return []

    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except (json.JSONDecodeError, TypeError):
        pass

    return [part.strip() for part in raw.split(";") if part.strip()]


def compile_evidence_terms(evidence_df: pd.DataFrame) -> dict[str, list[tuple[str, re.Pattern]]]:
    """Compile literal phrase patterns grouped by technology ID."""
    required = {"technology_id", "term"}
    missing = required - set(evidence_df.columns)
    if missing:
        raise ValueError(f"Evidence dictionary missing columns: {sorted(missing)}")

    compiled: dict[str, list[tuple[str, re.Pattern]]] = {}
    for _, row in evidence_df.iterrows():
        technology_id = str(row["technology_id"]).strip().upper()
        term = str(row["term"]).strip()
        if not technology_id or not term:
            continue

        # Phrase matching tolerates punctuation/spacing differences, but does
        # not use stemming, semantic similarity, or fuzzy matching.
        tokens = term.split()
        body = r"[\W_]+".join(re.escape(token) for token in tokens)
        pattern = re.compile(r"(?<!\w)" + body + r"(?!\w)", re.IGNORECASE)
        compiled.setdefault(technology_id, []).append((term, pattern))

    return compiled


def find_evidence(text: str, patterns: list[tuple[str, re.Pattern]]) -> list[str]:
    if not text:
        return []
    return [term for term, pattern in patterns if pattern.search(text)]


def get_text_language_status(row: pd.Series) -> str:
    languages = [
        str(row.get("title_language", "") or "").strip().lower(),
        str(row.get("abstract_language", "") or "").strip().lower(),
    ]
    languages = [x for x in languages if x and x not in {"nan", "none"}]

    if any(x in {"en", "eng", "english"} for x in languages):
        return "english_available"
    if languages:
        return "non_english_or_unknown_only"
    return "language_metadata_missing"


def load_mapping(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing CPC technology mapping: {path}")

    mapping = pd.read_csv(path, dtype=str).fillna("")
    required = {"cpc_group", "technology_id", "mapping_type"}
    missing = required - set(mapping.columns)
    if missing:
        raise ValueError(f"Mapping CSV missing columns: {sorted(missing)}")

    mapping["cpc_group_norm"] = mapping["cpc_group"].map(normalize_cpc)
    mapping["technology_id"] = mapping["technology_id"].str.strip().str.upper()
    mapping["mapping_type_norm"] = mapping["mapping_type"].str.strip().str.upper()

    allowed = {"DIRECT", "CONTEXTUAL", "MULTI-CATEGORY"}
    invalid = sorted(set(mapping["mapping_type_norm"]) - allowed - {""})
    if invalid:
        raise ValueError(
            "Unsupported mapping_type value(s): "
            + ", ".join(invalid)
            + ". Use DIRECT, CONTEXTUAL, or MULTI-CATEGORY."
        )

    mapping = mapping[
        (mapping["cpc_group_norm"] != "")
        & (mapping["technology_id"] != "")
        & (mapping["mapping_type_norm"].isin(allowed))
    ].copy()

    # Duplicate identical mapping rows make results ambiguous.
    duplicate_mask = mapping.duplicated(
        ["cpc_group_norm", "technology_id", "mapping_type_norm"],
        keep=False,
    )
    if duplicate_mask.any():
        duplicates = mapping.loc[
            duplicate_mask, ["cpc_group", "technology_id", "mapping_type"]
        ]
        raise ValueError(
            "Duplicate CPC/category/mapping-type rows found:\n"
            + duplicates.to_string(index=False)
        )

    return mapping


def best_mapping_rows_for_symbol(
    symbol: str, mapping: pd.DataFrame
) -> list[dict[str, str]]:
    """
    Return the most-specific matching mapping row(s) for one CPC symbol.
    A specific subgroup mapping overrides a broader parent mapping for that
    symbol. Equally specific mappings to multiple categories are retained.
    """
    matches = mapping[
        mapping["cpc_group_norm"].apply(
            lambda group: cpc_matches_symbol(symbol, group)
        )
    ]
    if matches.empty:
        return []

    longest = matches["cpc_group_norm"].str.len().max()
    matches = matches[matches["cpc_group_norm"].str.len() == longest]

    return [
        {
            "cpc_group": row["cpc_group"],
            "technology_id": row["technology_id"],
            "mapping_type": row["mapping_type_norm"],
        }
        for _, row in matches.iterrows()
    ]


def classify_publication(
    row: pd.Series,
    mapping: pd.DataFrame,
    evidence_patterns: dict[str, list[tuple[str, re.Pattern]]],
) -> dict[str, Any]:
    cpc_symbols = sorted(
        {normalize_cpc(x) for x in parse_list_cell(row.get("cpc_codes", ""))}
        - {""}
    )

    title = str(row.get("title", "") or "")
    abstract = str(row.get("abstract", "") or "")
    if title.lower() == "nan":
        title = ""
    if abstract.lower() == "nan":
        abstract = ""

    text = f"{title}\n{abstract}"
    language_status = get_text_language_status(row)

    assigned: dict[str, list[dict[str, Any]]] = {}
    review_items: list[dict[str, Any]] = []
    unmapped_cpcs: list[str] = []
    matched_mapping_rows: list[dict[str, str]] = []

    for symbol in cpc_symbols:
        rows = best_mapping_rows_for_symbol(symbol, mapping)
        if not rows:
            unmapped_cpcs.append(symbol)
            continue

        for map_row in rows:
            matched_mapping_rows.append(
                {
                    "observed_cpc": symbol,
                    **map_row,
                }
            )
            technology_id = map_row["technology_id"]
            mapping_type = map_row["mapping_type"]

            if mapping_type in {"DIRECT", "MULTI-CATEGORY"}:
                assigned.setdefault(technology_id, []).append(
                    {
                        "observed_cpc": symbol,
                        "mapped_cpc_group": map_row["cpc_group"],
                        "mapping_type": mapping_type,
                        "evidence_terms": [],
                        "evidence_source": "cpc_mapping",
                        "assignment_status": "ASSIGNED_DIRECT",
                    }
                )
                continue

            terms = evidence_patterns.get(technology_id, [])
            title_hits = find_evidence(title, terms)
            abstract_hits = find_evidence(abstract, terms)
            all_hits = sorted(set(title_hits + abstract_hits))

            if all_hits:
                sources = []
                if title_hits:
                    sources.append("title")
                if abstract_hits:
                    sources.append("abstract")

                assigned.setdefault(technology_id, []).append(
                    {
                        "observed_cpc": symbol,
                        "mapped_cpc_group": map_row["cpc_group"],
                        "mapping_type": mapping_type,
                        "evidence_terms": all_hits,
                        "evidence_source": "+".join(sources),
                        "assignment_status": "ASSIGNED_CONTEXTUAL",
                    }
                )
            else:
                status = (
                    "REVIEW_LANGUAGE"
                    if language_status != "english_available"
                    else "REVIEW_NO_CONTEXT_EVIDENCE"
                )
                review_items.append(
                    {
                        "observed_cpc": symbol,
                        "mapped_cpc_group": map_row["cpc_group"],
                        "technology_id": technology_id,
                        "mapping_type": mapping_type,
                        "review_status": status,
                        "reason": (
                            "English evidence terms cannot establish a negative "
                            "result for non-English/unknown text."
                            if status == "REVIEW_LANGUAGE"
                            else "Contextual CPC mapping had no matching evidence term."
                        ),
                    }
                )

    technology_ids = sorted(assigned)
    if technology_ids:
        mapping_status = (
            "ASSIGNED_WITH_REVIEW"
            if review_items
            else "ASSIGNED"
        )
    elif review_items:
        mapping_status = "REVIEW"
    else:
        mapping_status = "UNMAPPED"

    return {
        "technology_ids": json.dumps(technology_ids, ensure_ascii=False),
        "technology_mapping_status": mapping_status,
        "technology_mapping_evidence": json.dumps(
            [item for items in assigned.values() for item in items],
            ensure_ascii=False,
        ),
        "matched_technology_cpc_mappings": json.dumps(
            matched_mapping_rows, ensure_ascii=False
        ),
        "technology_review_items": json.dumps(review_items, ensure_ascii=False),
        "unmapped_cpc_codes": json.dumps(unmapped_cpcs, ensure_ascii=False),
        "technology_text_language_status": language_status,
        "technology_mapping_version": MAPPING_VERSION,
    }


def aggregate_families(publications: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    family_col = "family_id"
    if family_col not in publications.columns:
        raise ValueError("Input data requires a family_id column.")

    rows = []
    for family_id, group in publications.groupby(family_col, dropna=False):
        family_id = str(family_id).strip()
        if not family_id or family_id.lower() in {"nan", "none"}:
            # Do not merge records with missing family IDs into one family.
            for index, record in group.iterrows():
                family_id_fallback = str(
                    record.get("publication_number", f"ROW_{index}")
                )
                rows.append(
                    build_family_row(family_id_fallback, pd.DataFrame([record]))
                )
        else:
            rows.append(build_family_row(family_id, group))

    family_df = pd.DataFrame(rows)

    distribution_rows = []
    for _, family in family_df.iterrows():
        technologies = family["technology_ids_list"]
        if not technologies:
            continue
        contribution = 1.0 / len(technologies)
        for technology_id in technologies:
            distribution_rows.append(
                {
                    "technology_id": technology_id,
                    "fractional_family_count": contribution,
                }
            )

    if distribution_rows:
        distribution = (
            pd.DataFrame(distribution_rows)
            .groupby("technology_id", as_index=False)["fractional_family_count"]
            .sum()
        )
        distribution["fractional_family_count"] = distribution[
            "fractional_family_count"
        ].round(4)
    else:
        distribution = pd.DataFrame(
            columns=["technology_id", "fractional_family_count"]
        )

    return family_df, distribution


def build_family_row(family_id: str, group: pd.DataFrame) -> dict[str, Any]:
    technologies: set[str] = set()
    review_statuses: set[str] = set()
    unmapped: set[str] = set()

    for value in group["technology_ids"]:
        technologies.update(parse_list_cell(value))
    for value in group["technology_mapping_status"]:
        review_statuses.add(str(value))
    for value in group["unmapped_cpc_codes"]:
        unmapped.update(parse_list_cell(value))

    tech_list = sorted(technologies)
    if tech_list:
        status = (
            "ASSIGNED_WITH_REVIEW"
            if any(x in {"REVIEW", "ASSIGNED_WITH_REVIEW"} for x in review_statuses)
            else "ASSIGNED"
        )
    elif "REVIEW" in review_statuses:
        status = "REVIEW"
    else:
        status = "UNMAPPED"

    return {
        "family_id": family_id,
        "publication_count": int(len(group)),
        "publication_numbers": json.dumps(
            sorted(set(group.get("publication_number", pd.Series(dtype=str)).astype(str))),
            ensure_ascii=False,
        ),
        "technology_ids": json.dumps(tech_list, ensure_ascii=False),
        "technology_ids_list": tech_list,
        "technology_mapping_status": status,
        "unmapped_cpc_codes": json.dumps(sorted(unmapped), ensure_ascii=False),
        "fractional_contribution_per_technology": (
            round(1.0 / len(tech_list), 6) if tech_list else 0.0
        ),
    }


def main() -> None:
    for path in (INPUT_FILE, MAPPING_FILE, EVIDENCE_FILE):
        if not path.exists():
            raise FileNotFoundError(f"Required input not found: {path}")

    publications = pd.read_csv(INPUT_FILE, dtype=str, keep_default_na=False)
    required_input = {
        "family_id",
        "publication_number",
        "title",
        "abstract",
        "cpc_codes",
        AI_LABEL_COLUMN,
    }
    missing = required_input - set(publications.columns)
    if missing:
        raise ValueError(f"Patent input missing columns: {sorted(missing)}")

    mapping = load_mapping(MAPPING_FILE)
    evidence_df = pd.read_csv(EVIDENCE_FILE, dtype=str).fillna("")
    evidence_patterns = compile_evidence_terms(evidence_df)

    ai_mask = publications[AI_LABEL_COLUMN].str.strip().str.upper() == "AI"
    ai_publications = publications.loc[ai_mask].copy()

    results = ai_publications.apply(
        lambda row: classify_publication(row, mapping, evidence_patterns),
        axis=1,
        result_type="expand",
    )
    classified = pd.concat([ai_publications, results], axis=1)

    family_df, distribution = aggregate_families(classified)

    review_df = classified[
        classified["technology_mapping_status"].isin(
            {"REVIEW", "ASSIGNED_WITH_REVIEW"}
        )
    ].copy()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    classified.to_csv(
        OUTPUT_DIR / "pilot_patents_technology_classified_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )
    family_df.drop(columns=["technology_ids_list"]).to_csv(
        OUTPUT_DIR / "technology_family_assignments_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )
    review_df.to_csv(
        OUTPUT_DIR / "technology_mapping_review_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )
    distribution.to_csv(
        OUTPUT_DIR / "technology_distribution_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("\n========== AI TECHNOLOGY MAPPING ==========")
    print(f"Input publications: {len(publications)}")
    print(f"AI-identified publications: {len(ai_publications)}")
    print(f"Unique AI-identified families: {classified["family_id"].nunique()}")
    print(f"Families with at least one technology assignment: "
          f"{(family_df["technology_mapping_status"].isin(["ASSIGNED", "ASSIGNED_WITH_REVIEW"])).sum()}")
    print(f"Families requiring review: {(family_df["technology_mapping_status"] == "REVIEW").sum()}")
    print(f"Unmapped families: {(family_df["technology_mapping_status"] == "UNMAPPED").sum()}")
    print(f"Operational CPC mapping rows: {len(mapping)}")
    print(f"Evidence terms: {len(evidence_df)}")
    print("\nPublication mapping statuses:")
    if len(classified):
        print(classified["technology_mapping_status"].value_counts().to_string())
    print("\nFamily mapping statuses:")
    if len(family_df):
        print(family_df["technology_mapping_status"].value_counts().to_string())
    print("\nFractional technology distribution:")
    if len(distribution):
        print(distribution.to_string(index=False))
    else:
        print("No technology assignments yet.")

    print(f"\nSaved outputs to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
