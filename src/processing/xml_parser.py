import re
from pathlib import Path

import pandas as pd
from lxml import etree


def get_text(element, xpath):
    """Extract and combine text from matching XML elements."""
    values = element.xpath(xpath)

    texts = [
        " ".join(value.itertext()).strip()
        for value in values
        if hasattr(value, "itertext")
    ]

    return " ".join(text for text in texts if text) or None


def get_text_with_language(element, xpath):
    """Extract text while preserving language metadata."""
    values = element.xpath(xpath)
    results = []

    for value in values:
        text = " ".join(
            part.strip()
            for part in value.itertext()
            if part.strip()
        )

        if text:
            results.append({
                "language": value.get("lang"),
                "text": text
            })

    return results


def get_names_by_format(element, parent_name, child_name):
    """
    Extract names using one preferred data-format.

    Prefer original names, then fall back to epodoc,
    then any available representation.
    """
    parent = element.xpath(
        f'.//*[local-name()="{parent_name}"]'
    )

    if not parent:
        return []

    parent = parent[0]

    formats = ["original", "epodoc"]

    for data_format in formats:
        names = parent.xpath(
            f'./*[local-name()="{child_name}"]'
            f'[@data-format="{data_format}"]'
            '/*[local-name()="'
            + ("applicant-name" if child_name == "applicant"
               else "inventor-name")
            + '"]/*[local-name()="name"]/text()'
        )

        cleaned = list(dict.fromkeys(
            name.strip() for name in names if name.strip()
        ))

        if cleaned:
            return cleaned

    # Fallback for XML without a recognized data-format.
    name_element = (
        "applicant-name"
        if child_name == "applicant"
        else "inventor-name"
    )

    names = parent.xpath(
        f'.//*[local-name()="{name_element}"]'
        '/*[local-name()="name"]/text()'
    )

    return list(dict.fromkeys(
        name.strip() for name in names if name.strip()
    ))


def get_document_id(reference, document_type="docdb"):
    """Return the requested document-id element."""
    matches = reference.xpath(
        f'./*[local-name()="document-id"]'
        f'[@document-id-type="{document_type}"]'
    )

    return matches[0] if matches else None


def get_document_id_value(document_id, field):
    """Extract a field from a document-id element."""
    if document_id is None:
        return None

    values = document_id.xpath(
        f'./*[local-name()="{field}"]/text()'
    )

    return values[0].strip() if values else None


def extract_ipc_codes(xml_element):
    """Extract complete IPC symbols from DOCDB or OPS XML."""
    raw_values = xml_element.xpath(
        './/*[local-name()="classifications-ipcr"]'
        '/*[local-name()="classification-ipcr"]'
        '/*[local-name()="text"]/text()'
    )

    codes = []

    for value in raw_values:
        normalized = " ".join(value.split())

        match = re.match(
            r"^([A-HY]\d{2}[A-Z])\s*(\d+\s*/\s*\d+)",
            normalized
        )

        if match:
            code = (
                f"{match.group(1)} "
                f"{match.group(2).replace(' ', '')}"
            )
            codes.append(code)

    return list(dict.fromkeys(codes))


def extract_cpc_codes(xml_element):
    """Extract CPC symbols from text-based or structured XML."""

    codes = []

    classifications = xml_element.xpath(
        './/*[local-name()="patent-classifications"]'
        '/*[local-name()="patent-classification"]'
    )

    for classification in classifications:

        scheme_elements = classification.xpath(
            './*[local-name()="classification-scheme"]'
        )

        scheme = (
            scheme_elements[0].get("scheme", "").upper()
            if scheme_elements else ""
        )

        if scheme not in ("CPC", "CPCI"):
            continue

        # Text-based classification symbol.
        symbol = classification.xpath(
            './*[local-name()="classification-symbol"]/text()'
        )

        if symbol:
            code = " ".join(symbol[0].split())

            if code:
                codes.append(code)

            continue

        # Structured classification components.
        fields = {}

        for field in [
            "section",
            "class",
            "subclass",
            "main-group",
            "subgroup"
        ]:
            values = classification.xpath(
                f'./*[local-name()="{field}"]/text()'
            )

            fields[field] = (
                values[0].strip() if values else ""
            )

        if all(fields.values()):
            code = (
                f"{fields['section']}"
                f"{fields['class']}"
                f"{fields['subclass']} "
                f"{fields['main-group']}/"
                f"{fields['subgroup']}"
            )

            codes.append(code)

    return list(dict.fromkeys(codes))

def parse_patent(xml_element):

    # Publication details
    country_code = xml_element.get("country")

    publication_number = (
        (country_code or "")
        + (xml_element.get("doc-number") or "")
        + (xml_element.get("kind") or "")
    )

    family_id = xml_element.get("family-id")

    # Publication date: DOCDB attribute first, OPS reference fallback.
    publication_date = xml_element.get("date-publ")

    if not publication_date:
        publication_refs = xml_element.xpath(
            './/*[local-name()="publication-reference"]'
        )

        for reference in publication_refs:
            doc_id = get_document_id(reference, "docdb")

            publication_date = get_document_id_value(
                doc_id, "date"
            )

            if publication_date:
                break

    # Bibliographic information
    title = get_text(
        xml_element,
        './/*[local-name()="invention-title"]'
    )

    abstract = get_text(
        xml_element,
        './/*[local-name()="abstract"]'
        '/*[local-name()="p"]'
    )

    title_variants = get_text_with_language(
        xml_element,
        './/*[local-name()="invention-title"]'
    )

    abstract_variants = get_text_with_language(
        xml_element,
        './/*[local-name()="abstract"]'
    )

    # Application references
    application_refs = xml_element.xpath(
        './/*[local-name()="application-reference"]'
    )

    application_number = None
    original_application_number = None
    representative_application_number = None

    for reference in application_refs:

        docdb_id = get_document_id(reference, "docdb")

        # DOCDB bulk XML may have no document-id-type attribute.
        if docdb_id is None and reference.get("data-format") == "docdb":
            ids = reference.xpath(
                './*[local-name()="document-id"]'
            )
            docdb_id = ids[0] if ids else None

        original_id = get_document_id(reference, "original")

        # OPS: original application number.
        if original_id is not None and original_application_number is None:
            original_application_number = get_document_id_value(
                original_id, "doc-number"
            )

        # DOCDB-normalized application number.
        if docdb_id is not None:
            ref_country = get_document_id_value(
                docdb_id, "country"
            )
            ref_number = get_document_id_value(
                docdb_id, "doc-number"
            )

            if (
                ref_number
                and ref_country == country_code
                and application_number is None
            ):
                application_number = ref_number

            if reference.get("is-representative") == "YES":
                representative_application_number = ref_number

        # Fallback for a document without a DOCDB ID.
        if (
            application_number is None
            and original_id is not None
        ):
            application_number = get_document_id_value(
                original_id, "doc-number"
            )

    # Applicants and inventors
    applicants = get_names_by_format(
        xml_element,
        "applicants",
        "applicant"
    )

    inventors = get_names_by_format(
        xml_element,
        "inventors",
        "inventor"
    )

    # Classifications
    ipc_codes = extract_ipc_codes(xml_element)
    cpc_codes = extract_cpc_codes(xml_element)

    # Priority dates
    priority_dates = []

    priority_claims = xml_element.xpath(
        './/*[local-name()="priority-claim"]'
    )

    for claim in priority_claims:
        doc_id = get_document_id(claim, "docdb")

        if doc_id is None:
            ids = claim.xpath(
                './*[local-name()="document-id"]'
            )
            doc_id = ids[0] if ids else None

        date = get_document_id_value(doc_id, "date")

        if date and len(date) == 8 and date.isdigit():
            priority_dates.append(date)

    # Family publications
    family_members = xml_element.xpath(
        './/*[local-name()="family-member"]'
        '/*[local-name()="publication-reference"]'
        '/*[local-name()="document-id"]'
    )

    family_publications = []

    for member in family_members:
        country = get_document_id_value(member, "country") or ""
        number = get_document_id_value(member, "doc-number") or ""
        kind = get_document_id_value(member, "kind") or ""

        publication = country + number + kind

        if publication:
            family_publications.append(publication)

    family_publications = list(dict.fromkeys(family_publications))

    return {
        "publication_number": publication_number,
        "country_code": country_code,
        "publication_date": publication_date,
        "application_number": application_number,
        "original_application_number": original_application_number,
        "representative_application_number": representative_application_number,
        "family_id": family_id,
        "title": title,
        "abstract": abstract,
        "title_variants": title_variants,
        "abstract_variants": abstract_variants,
        "applicants": applicants,
        "inventors": inventors,
        "ipc_codes": ipc_codes,
        "cpc_codes": cpc_codes,
        "earliest_priority_date": (
            min(priority_dates) if priority_dates else None
        ),
        "family_publications": family_publications
    }


def parse_docdb_file(xml_path):

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        recover=False
    )

    tree = etree.parse(str(xml_path), parser)
    root = tree.getroot()

    records = []

    for patent in root.xpath(
        './*[local-name()="exchange-document"]'
    ):
        records.append(parse_patent(patent))

    return pd.DataFrame(records)


def parse_ops_file(xml_path):

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        recover=False
    )

    tree = etree.parse(str(xml_path), parser)
    root = tree.getroot()

    records = []

    # OPS hierarchy:
    # world-patent-data
    #   └── exchange-documents
    #       └── exchange-document

    documents = root.xpath(
        './/*[local-name()="exchange-documents"]'
        '/*[local-name()="exchange-document"]'
    )

    for patent in documents:
        records.append(parse_patent(patent))

    return pd.DataFrame(records)


if __name__ == "__main__":

    xml_path = Path(
        "data/raw/docdb_sample/"
        "DOCDB-202538-Amend-PubDate20250912AndBefore-IN-0001.xml"
    )

    output_path = Path("data/interim")
    output_path.mkdir(parents=True, exist_ok=True)

    df = parse_docdb_file(xml_path)

    df.to_csv(
        output_path / "parsed_patents.csv",
        index=False
    )

    print("DOCDB parsing completed!")
    print("Total records:", len(df))
    print("Columns:", df.columns.tolist())
    print(df.head())
