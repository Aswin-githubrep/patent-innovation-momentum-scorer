
from lxml import etree


def extract_publication_references(xml_content):
    """
    Extract publication references from an OPS search response.
    """

    root = etree.fromstring(xml_content)

    references = root.xpath(
        './/*[local-name()="search-result"]'
        '/*[local-name()="publication-reference"]'
    )

    publications = []

    for reference in references:

        document_ids = reference.xpath(
            './*[local-name()="document-id"]'
            '[@document-id-type="docdb"]'
        )

        if not document_ids:
            continue

        document = document_ids[0]

        def get_value(tag):
            values = document.xpath(
                f'./*[local-name()="{tag}"]/text()'
            )
            return values[0].strip() if values else None

        country = get_value("country")
        number = get_value("doc-number")
        kind = get_value("kind")

        if not all([country, number, kind]):
            continue

        publications.append({
            "publication_number": f"{country}{number}{kind}",
            "country_code": country,
            "document_number": number,
            "kind_code": kind,
            "family_id": reference.get("family-id")
        })

    return publications


if __name__ == "__main__":

    from pathlib import Path

    search_file = Path(
        "data/raw/ops_test/automated_search.xml"
    )

    publications = extract_publication_references(
        search_file.read_bytes()
    )

    print("Publications extracted:", len(publications))

    for publication in publications:
        print(publication)
