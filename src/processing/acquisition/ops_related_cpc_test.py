"""
Retrieve a small OECD AI-related CPC sample through EPO OPS.

Run from the project root:
    python -m src.processing.acquisition.ops_related_cpc_test

Reuses OPSClient and extract_publication_references. Writes to a separate
folder and does not overwrite the original ops_test sample.
"""
from pathlib import Path
import time

from src.processing.acquisition.ops_client import OPSClient
from src.processing.acquisition.ops_search_parser import extract_publication_references

# B60W30 appears in OECD 2025 Annex B, Table A B.2.
# QUERY = (
#     'cpc=/low B60W30 '
#     'and pd within "20000101 20251231"'
# )
# QUERY = (
#     'cpc=/low B60W30 '
#     'and pd within "20100101 20101231"'
# )

QUERY = (
    'cpc=/low B60W30 '
    'and pd within "20200101 20201231"'
)
START = 1001
END = 1020

# RAW_DIR = Path("data/raw/ops_related_cpc_test_2010")
# RAW_DIR = Path(
#     "data/raw/ops_related_cpc_test_2020"
# )
RAW_DIR = Path(
    "data/raw/ops_related_cpc_test_2020_middle"
)

SEARCH_DIR = RAW_DIR / "search"
BIBLIO_DIR = RAW_DIR / "bibliographic"


def main():
    SEARCH_DIR.mkdir(parents=True, exist_ok=True)
    BIBLIO_DIR.mkdir(parents=True, exist_ok=True)

    client = OPSClient()

    print("Searching EPO OPS for OECD AI-related CPC sample...")
    print("CQL:", QUERY)

    search_xml = client.search_patents(QUERY, start=START, end=END)
    search_path = SEARCH_DIR / "b60w30_search.xml"
    client.save_xml(search_xml, search_path)

    publications = extract_publication_references(search_xml)
    print("Publication references extracted:", len(publications))

    successful = []
    failed = []

    for index, publication in enumerate(publications, start=1):
        publication_number = publication["publication_number"]
        output_path = BIBLIO_DIR / f"{publication_number}.xml"

        print(f"\n[{index}/{len(publications)}] Retrieving {publication_number}")

        try:
            if output_path.exists():
                print("Already downloaded; skipping.")
                successful.append(publication_number)
                continue

            xml_content = client.retrieve_bibliographic_record(publication_number)
            client.save_xml(xml_content, output_path)
            successful.append(publication_number)
            time.sleep(1)

        except Exception as exc:
            failed.append({"publication_number": publication_number, "error": str(exc)})
            print("Retrieval failed:", exc)

    print("\n========== RELATED-CPC TEST SUMMARY ==========")
    print("CQL query:", QUERY)
    print("Requested range:", f"{START}-{END}")
    print("Search references:", len(publications))
    print("Bibliographic records retrieved:", len(successful))
    print("Failures:", len(failed))
    print("Search XML:", search_path)
    print("Bibliographic XML folder:", BIBLIO_DIR)

    if failed:
        print("\nFailed records:")
        for item in failed:
            print(item)


if __name__ == "__main__":
    main()
