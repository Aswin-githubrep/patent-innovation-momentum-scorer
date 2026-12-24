"""
OECD 2025 rule-based AI patent classifier.

Run from the project root:
    python -m src.processing.classify_ai_patents

Reference files:
    data/reference/ai_patent_reference_v2/core_ai_cpc.csv
    data/reference/ai_patent_reference_v2/ai_related_cpc.csv
    data/reference/ai_patent_reference_v2/ai_keywords.csv

Input:
    data/interim/pilot_patents_consolidated_v2.csv

Output:
    data/interim/pilot_patents_ai_classified_v2.csv

This is a transparent baseline implementation, not a validated final classifier.
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any, Iterable

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DIR = PROJECT_ROOT / "data" / "reference" / "ai_patent_reference_v2"
INPUT_FILE = PROJECT_ROOT / "data" / "interim" / "pilot_patents_consolidated_v2.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "interim" / "pilot_patents_ai_classified_v2.csv"


def normalize_cpc(value: Any) -> str:
    """Normalize a CPC symbol while preserving group-boundary slashes."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return re.sub(r"\s+", "", str(value)).upper()


def parse_list_cell(value: Any) -> list[Any]:
    """
    Parse JSON lists, Python-list representations, or semicolon-separated values.

    Important: dictionary elements are preserved because DOCDB language variants
    are represented as dictionaries such as {"language": "en", "text": "..."}.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []

    if isinstance(value, list):
        return [item for item in value if item is not None and str(item).strip()]

    if isinstance(value, tuple):
        return [item for item in value if item is not None and str(item).strip()]

    raw = str(value).strip()
    if not raw or raw.lower() in {"nan", "none", "null"}:
        return []

    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [item for item in parsed if item is not None and str(item).strip()]
    except (json.JSONDecodeError, TypeError):
        pass

    try:
        parsed = ast.literal_eval(raw)
        if isinstance(parsed, (list, tuple)):
            return [item for item in parsed if item is not None and str(item).strip()]
    except (ValueError, SyntaxError):
        pass

    return [part.strip() for part in raw.split(";") if part.strip()]


def load_reference_tables(reference_dir: Path = REFERENCE_DIR):
    core_path = reference_dir / "core_ai_cpc.csv"
    related_path = reference_dir / "ai_related_cpc.csv"
    keywords_path = reference_dir / "ai_keywords.csv"

    for path in (core_path, related_path, keywords_path):
        if not path.exists():
            raise FileNotFoundError(
                f"Missing reference file: {path}\n"
                "Check that ai_patent_reference_v2 is inside data/reference/."
            )

    core = pd.read_csv(core_path, dtype=str).fillna("")
    related = pd.read_csv(related_path, dtype=str).fillna("")
    keywords = pd.read_csv(keywords_path, dtype=str).fillna("")

    core_codes = sorted({
        normalize_cpc(value)
        for value in core["classification_code"]
        if str(value).strip()
    })
    related_codes = sorted({
        normalize_cpc(value)
        for value in related["classification_code"]
        if str(value).strip()
    })
    keyword_rows = [
        (row["keyword"], row["matching_rule"])
        for _, row in keywords.iterrows()
        if row.get("keyword", "").strip()
    ]
    return core_codes, related_codes, keyword_rows


def cpc_group_matches(symbol: str, group_code: str) -> bool:
    """Match a CPC group without accidentally matching a sibling group prefix."""
    symbol = normalize_cpc(symbol)
    group_code = normalize_cpc(group_code)
    return bool(
        symbol
        and group_code
        and (symbol == group_code or symbol.startswith(group_code + "/"))
    )


def compile_keyword_patterns(keyword_rows: Iterable[tuple[str, str]]):
    patterns = []

    for keyword, matching_rule in keyword_rows:
        phrase = keyword.strip()
        if not phrase:
            continue

        if matching_rule == "contextual_transformer_phrase" and "(...)" in phrase:
            anchor = phrase.split("(...)")[0].strip()
            # Engineering approximation, not a limit specified by OECD:
            # allow up to 8 intervening word tokens before "transformer".
            pattern = re.compile(
                r"\b" + re.escape(anchor)
                + r"\b(?:[\W_]+\w+){0,8}[\W_]+\btransformer\b",
                flags=re.IGNORECASE,
            )
        else:
            tokens = phrase.split()
            body = r"[\W_]+".join(re.escape(token) for token in tokens)
            pattern = re.compile(
                r"(?<!\w)" + body + r"(?!\w)",
                flags=re.IGNORECASE,
            )

        patterns.append((phrase, pattern))

    return patterns


def find_keyword_matches(text: str, patterns) -> list[str]:
    if not isinstance(text, str) or not text.strip():
        return []
    return [
        phrase
        for phrase, pattern in patterns
        if pattern.search(text)
    ]


def get_language_status(row: pd.Series) -> str:
    """Read language metadata from OPS fields and DOCDB variant dictionaries."""
    languages = []

    for field in ("title_language", "abstract_language"):
        value = str(row.get(field, "") or "").strip().lower()
        if value and value not in {"nan", "none", "null"}:
            languages.append(value)

    for field in ("title_variants", "abstract_variants"):
        for variant in parse_list_cell(row.get(field, "")):
            if isinstance(variant, dict):
                language = str(variant.get("language") or "").strip().lower()
                if language and language not in {"nan", "none", "null"}:
                    languages.append(language)

    if any(language in {"en", "eng", "english"} for language in languages):
        return "english_available"

    if languages:
        return "non_english_or_unknown_only"

    return "language_metadata_missing"


def classify_record(
    row: pd.Series,
    core_codes,
    related_codes,
    keyword_patterns,
):
    cpc_symbols = parse_list_cell(row.get("cpc_codes", ""))
    normalized_symbols = [
        normalize_cpc(symbol)
        for symbol in cpc_symbols
        if normalize_cpc(symbol)
    ]

    core_matches = sorted({
        group
        for group in core_codes
        if any(cpc_group_matches(symbol, group) for symbol in normalized_symbols)
    })
    related_matches = sorted({
        group
        for group in related_codes
        if any(cpc_group_matches(symbol, group) for symbol in normalized_symbols)
    })

    title = row.get("title", "")
    abstract = row.get("abstract", "")
    title = "" if pd.isna(title) else str(title)
    abstract = "" if pd.isna(abstract) else str(abstract)

    combined_text = f"{title}\n{abstract}"
    keyword_matches = find_keyword_matches(combined_text, keyword_patterns)
    language_status = get_language_status(row)

    # Preserve the project's existing OECD-inspired decision rules.
    if core_matches:
        label = "AI"
        reason = "core_cpc_match"
        evidence_status = "sufficient"
    elif related_matches and keyword_matches:
        label = "AI"
        reason = "related_cpc_and_keyword_match"
        evidence_status = "sufficient"
    elif related_matches and not (title.strip() or abstract.strip()):
        label = "REVIEW"
        reason = "related_cpc_but_text_missing"
        evidence_status = "insufficient_text_evidence"
    elif related_matches and language_status != "english_available":
        label = "REVIEW"
        reason = "related_cpc_but_no_english_text_available"
        evidence_status = "insufficient_text_evidence"
    elif related_matches:
        label = "NOT_IDENTIFIED"
        reason = "related_cpc_without_keyword_match"
        evidence_status = "text_checked_no_match"
    elif not normalized_symbols:
        label = "REVIEW"
        reason = "cpc_data_missing"
        evidence_status = "insufficient_cpc_evidence"
    else:
        label = "NOT_IDENTIFIED"
        reason = "no_oecd_cpc_group_match"
        evidence_status = "sufficient"

    return {
        "is_ai_oecd2025": label == "AI",
        "ai_classification_oecd2025": label,
        "ai_classification_reason": reason,
        "ai_evidence_status": evidence_status,
        "matched_core_cpc_groups": json.dumps(core_matches, ensure_ascii=False),
        "matched_related_cpc_groups": json.dumps(related_matches, ensure_ascii=False),
        "matched_ai_keywords": json.dumps(keyword_matches, ensure_ascii=False),
        "ai_keyword_match_count": len(keyword_matches),
        "text_language_status": language_status,
    }


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}\n"
            "Run the revised consolidation script first."
        )

    df = pd.read_csv(INPUT_FILE, dtype=str, keep_default_na=False)

    required = {"title", "abstract", "cpc_codes"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Input CSV is missing required columns: {sorted(missing)}. "
            f"Available columns: {list(df.columns)}"
        )

    core_codes, related_codes, keyword_rows = load_reference_tables()
    keyword_patterns = compile_keyword_patterns(keyword_rows)

    results = df.apply(
        lambda row: classify_record(
            row, core_codes, related_codes, keyword_patterns
        ),
        axis=1,
        result_type="expand",
    )

    output = pd.concat([df, results], axis=1)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("OECD 2025 AI patent baseline classification complete.")
    print(f"Input records: {len(df):,}")
    print(f"Core CPC groups loaded: {len(core_codes)}")
    print(f"AI-related CPC groups loaded: {len(related_codes)}")
    print(f"AI keywords loaded: {len(keyword_patterns)}")

    print("\nClassification counts:")
    print(
        output["ai_classification_oecd2025"]
        .value_counts(dropna=False)
        .to_string()
    )

    print("\nEvidence status counts:")
    print(
        output["ai_evidence_status"]
        .value_counts(dropna=False)
        .to_string()
    )

    if "abstract" in output.columns:
        missing_abstracts = output["abstract"].astype(str).str.strip().eq("").sum()
        print(f"\nRecords with missing abstracts: {missing_abstracts}")

    print(f"\nSaved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
