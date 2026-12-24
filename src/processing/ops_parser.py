
from lxml import etree
from pathlib import Path
import pandas as pd
import re
import json


def text_of(element, xpath):
    values = element.xpath(xpath)
    return " ".join(
        " ".join(v.itertext()).strip()
        for v in values
    ) or None


def parse_ops_patent(patent):

    # biblio = patent.find("bibliographic-data")
    biblio_nodes = patent.xpath(
    './*[local-name()="bibliographic-data"]'
)
    biblio = biblio_nodes[0] if biblio_nodes else None
    if biblio is None:
        return None

    # Publication details
    publication = biblio.xpath(
        './*[local-name()="publication-reference"]'
        '/*[local-name()="document-id"]'
        '[@document-id-type="docdb"]'
    )

    publication = publication[0] if publication else None

    if publication is None:
        return None

    def child_text(parent, tag):
        result = parent.xpath(
            f'./*[local-name()="{tag}"]/text()'
        )
        return result[0].strip() if result else None

    country = child_text(publication, "country")
    number = child_text(publication, "doc-number")
    kind = child_text(publication, "kind")
    publication_date = child_text(publication, "date")

    # Application details
    application = biblio.xpath(
        './/*[local-name()="application-reference"]'
        '/*[local-name()="document-id"]'
        '[@document-id-type="docdb"]'
    )

    application = application[0] if application else None

    application_number = (
        child_text(application, "doc-number")
        if application is not None else None
    )

    application_date = (
        child_text(application, "date")
        if application is not None else None
    )

    # Priority dates
    priority_dates = biblio.xpath(
        './/*[local-name()="priority-claim"]'
        '/*[local-name()="document-id"]'
        '[@document-id-type="docdb"]'
        '/*[local-name()="date"]/text()'
    )

    # Applicants and inventors
    applicants = biblio.xpath(
        './/*[local-name()="applicants"]'
        '/*[local-name()="applicant"]'
        '/*[local-name()="applicant-name"]'
        '/*[local-name()="name"]/text()'
    )

    inventors = biblio.xpath(
        './/*[local-name()="inventors"]'
        '/*[local-name()="inventor"]'
        '/*[local-name()="inventor-name"]'
        '/*[local-name()="name"]/text()'
    )

    # Title
    titles = biblio.xpath(
        './*[local-name()="invention-title"]'
    )

    title = titles[0] if titles else None

    title_text = (
        " ".join(title.itertext()).strip()
        if title is not None else None
    )

    title_language = (
        title.get("lang") if title is not None else None
    )

    # Abstract
    abstracts = patent.xpath(
        './*[local-name()="abstract"]'
    )

    abstract = abstracts[0] if abstracts else None

    abstract_text = (
        " ".join(abstract.itertext()).strip()
        if abstract is not None else None
    )

    abstract_language = (
        abstract.get("lang") if abstract is not None else None
    )

    # IPC classifications
    ipc_codes = []

    for node in biblio.xpath(
        './/*[local-name()="classification-ipcr"]'
        '/*[local-name()="text"]'
    ):
        raw = " ".join(node.itertext())
        match = re.search(
            r'([A-H]\d{2}[A-Z]\s*\d+\s*/\s*\d+)',
            raw
        )
        if match:
            code = " ".join(match.group(1).split())
            code = re.sub(r"\s*/\s*", "/", code)
            ipc_codes.append(code)

    # CPC classifications
    cpc_codes = []

    for node in biblio.xpath(
        './/*[local-name()="patent-classification"]'
    ):
        def part(tag):
            values = node.xpath(
                f'./*[local-name()="{tag}"]/text()'
            )
            return values[0].strip() if values else ""

        section = part("section")
        class_no = part("class")
        subclass = part("subclass")
        main_group = part("main-group")
        subgroup = part("subgroup")

        if all([section, class_no, subclass,
                main_group, subgroup]):
            code = (
                f"{section}{class_no}{subclass} "
                f"{main_group}/{subgroup}"
            )
            cpc_codes.append(code)

    cpc_codes = list(dict.fromkeys(cpc_codes))
    ipc_codes = list(dict.fromkeys(ipc_codes))

    return {
        "publication_number": (
            f"{country}{number}{kind}"
        ),
        "country_code": country,
        "publication_date": publication_date,
        "application_number": application_number,
        "application_date": application_date,
        "family_id": patent.get("family-id"),
        "title": title_text,
        "title_language": title_language,
        "abstract": abstract_text,
        "abstract_language": abstract_language,
        "applicants": applicants,
        "inventors": inventors,
        "ipc_codes": ipc_codes,
        "cpc_codes": cpc_codes,
        "earliest_priority_date": (
            min(priority_dates) if priority_dates else None
        )
    }


def parse_ops_file(xml_path):

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False
    )

    tree = etree.parse(str(xml_path), parser)
    root = tree.getroot()

    patents = root.xpath(
        './/*[local-name()="exchange-document"]'
    )

    records = [
        record
        for patent in patents
        if (record := parse_ops_patent(patent))
    ]

    return pd.DataFrame(records)


if __name__ == "__main__":

    xml_path = Path(
        "data/raw/ops_test/response_1797178362272.xml"
    )

    output_dir = Path("data/interim")
    output_dir.mkdir(parents=True, exist_ok=True)

    df = parse_ops_file(xml_path)

    # Store list columns as JSON strings in CSV
    for column in ["applicants", "inventors",
                   "ipc_codes", "cpc_codes"]:
        df[column] = df[column].apply(
            lambda value: json.dumps(
                value, ensure_ascii=False
            )
        )

    df.to_csv(
        output_dir / "ops_patents_parsed.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("OPS parsing completed!")
    print("Total records:", len(df))
    print(df.T)
