
from pathlib import Path
import requests

from src.processing.acquisition.ops_auth import get_access_token


BASE_URL = "https://ops.epo.org/3.2/rest-services"


class OPSClient:

    def __init__(self):
        self.session = requests.Session()
        self.refresh_token()

    def refresh_token(self):
        """Authenticate and store a fresh access token."""
        token_info = get_access_token()
        self.access_token = token_info["access_token"]

        self.session.headers.update({
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/xml"
        })

    def search_patents(self, query, start=1, end=5):
        """Search published patent records."""

        if start < 1 or end < start:
            raise ValueError("Invalid result range.")

        if end - start + 1 > 100:
            raise ValueError("Maximum batch size is 100.")

        url = f"{BASE_URL}/published-data/search"

        params = {
            "q": query,
            "Range": f"{start}-{end}"
        }

        response = self.session.get(
            url,
            params=params,
            timeout=60
        )

        if response.status_code == 401:
            print("Access token expired. Refreshing...")
            self.refresh_token()

            response = self.session.get(
                url,
                params=params,
                timeout=60
            )

        if not response.ok:
            raise RuntimeError(
                f"OPS search failed: HTTP {response.status_code}. "
                f"Response: {response.text[:1000]}"
            )

        return response.content
    
    def retrieve_bibliographic_record(
        self,
        publication_number,
        reference_format="docdb"
    ):
        """Retrieve a detailed patent bibliographic record."""

        url = (
            f"{BASE_URL}/published-data/"
            f"publication/{reference_format}/"
            f"{publication_number}/biblio"
        )

        response = self.session.get(
            url,
            timeout=60
        )

        if response.status_code == 401:
            print("Access token expired. Refreshing...")
            self.refresh_token()

            response = self.session.get(
                url,
                timeout=60
            )

        if not response.ok:
            raise RuntimeError(
                f"Bibliographic retrieval failed: "
                f"HTTP {response.status_code}. "
                f"Response: {response.text[:1000]}"
            )

        return response.content


    @staticmethod
    def save_xml(xml_content, output_path):
        """Save the raw XML response."""

        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path.write_bytes(xml_content)

        print(f"XML saved: {output_path}")



if __name__ == "__main__":

    from src.processing.acquisition.ops_search_parser import (
        extract_publication_references
    )

    client = OPSClient()

    # Step 1: Search
    print("Searching EPO for AI-related patents...")

    search_xml = client.search_patents(
        query="cpc=G06N",
        start=1,
        end=5
    )

    client.save_xml(
        search_xml,
        "data/raw/ops_test/automated_search.xml"
    )

    # Step 2: Extract publication references
    publications = extract_publication_references(
        search_xml
    )

    print("Publications extracted:", len(publications))

    # Step 3: Retrieve each publication
    output_dir = Path("data/raw/ops_test/bibliographic")
    output_dir.mkdir(parents=True, exist_ok=True)

    successful = 0
    failed = []

    for index, publication in enumerate(publications, start=1):

        patent_number = publication["publication_number"]

        print(
            f"\n[{index}/{len(publications)}] "
            f"Retrieving {patent_number}..."
        )

        try:
            patent_xml = client.retrieve_bibliographic_record(
                publication_number=patent_number
            )

            output_path = (
                output_dir / f"{patent_number}.xml"
            )

            client.save_xml(patent_xml, output_path)
            successful += 1

        except Exception as error:
            failed.append({
                "publication_number": patent_number,
                "error": str(error)
            })
            print("Retrieval failed:", error)

    print("\n========== SUMMARY ==========")
    print("Search references:", len(publications))
    print("Successfully retrieved:", successful)
    print("Failed:", len(failed))

    for item in failed:
        print(item)


