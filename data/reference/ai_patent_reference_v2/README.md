# OECD 2025 AI patent reference — v2

This package adds the full 274-term keyword list from OECD (2025), Annex B, Table A B.1, alongside the previously prepared CPC reference tables.

## Files
- `core_ai_cpc.csv` — five core AI CPC groups.
- `ai_related_cpc.csv` — 95 AI-related CPC groups.
- `ai_keywords.csv` — 274 OECD AI-related keywords/phrases.
- `reference_manifest.csv` — source and caveats.
- `README.md` — this file.

## Keyword handling
- Ordinary terms are marked `exact_phrase`.
- The three entries containing `(...)` are marked `contextual_transformer_phrase`. The ellipsis is a placeholder, not literal text. OECD describes these Transformer phrases as requiring more flexible matching because the terms are not always contiguous.
- Original OECD spelling, capitalization, and unusual forms are preserved exactly as printed, including entries such as `connectionis`, `inductive logic programm`, and `vconvolutional neural`. Do not silently correct these in the baseline.
- Matching should be case-insensitive, but preserve the original source spelling in this reference file.

## Decision rule
1. Any patent with a core AI CPC group qualifies as AI.
2. Otherwise, a patent qualifies only if it has an AI-related CPC group AND at least one keyword in title or abstract.
3. No match means “not identified by this OECD baseline”; missing or unsupported-language text should be tracked separately as insufficient evidence.

## Source
Dernis, H., Aranda, L., Guellec, D. and Liu, L. (2025), *Identifying emerging AI technologies using patent data: A semi-automated approach*, OECD Publishing, Paris, DOI: https://doi.org/10.1787/d17e9a1a-en.
Annex B, Table A B.1, pp. 28–29. OECD © 2025, CC BY 4.0. Attribute OECD and identify adaptations; third-party material may have separate rights.

## Scope and caveats
The OECD vocabulary was elaborated using the most recent keyword list extracted from arXiv in May 2024. The OECD says it should be updated twice yearly. This is a faithful transcription baseline, not a claim that the list remains state-of-the-art indefinitely.
