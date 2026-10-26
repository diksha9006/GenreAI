
import csv
import time
from pathlib import Path

import requests

SEARCH_URL = "https://archive.org/advancedsearch.php"

REPORT_DIR = (
    Path(__file__).resolve().parents[1] / "reports"
)
OUTPUT_PATH = REPORT_DIR / "open_license_video_candidates.csv"

CATEGORIES = {
    "cooking": '"cooking" AND mediatype:movies',
    "dancing": '"dance" AND mediatype:movies',
    "sports": '"sports" AND mediatype:movies',
    "education": '"educational" AND mediatype:movies',
    "kids_cartoon": '"cartoon" AND mediatype:movies',
    "traveling": '"travel" AND mediatype:movies',
}

FIELDS = [
    "identifier",
    "title",
    "licenseurl",
    "rights",
    "mediatype",
    "publicdate",
]

session = requests.Session()
session.headers.update({
    "User-Agent": "GenreAI-Educational-Project/1.0"
})


def search_category(category, query):
    params = {
        "q": query,
        "fl[]": FIELDS,
        "rows": 100,
        "page": 1,
        "output": "json",
    }

    try:
        response = session.get(
            SEARCH_URL, params=params, timeout=30
        )
        response.raise_for_status()
        data = response.json()
        records = data.get("response", {}).get("docs", [])

    except (requests.RequestException, ValueError) as error:
        print(f"Search failed for {category}: {error}")
        return []

    results = []

    for record in records:
        license_url = str(record.get("licenseurl", ""))
        rights = str(record.get("rights", ""))

        # Keep records that declare a license or rights statement.
        # These still require manual verification.
        if not license_url.strip() and not rights.strip():
            continue

        results.append({
            "category": category,
            "identifier": record.get("identifier", ""),
            "title": record.get("title", ""),
            "license_url": license_url,
            "rights_information": rights,
            "public_date": record.get("publicdate", ""),
            "review_status": "MANUAL_REVIEW_REQUIRED",
        })

    return results


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    all_results = []

    for category, query in CATEGORIES.items():
        print(f"Searching: {category}")

        results = search_category(category, query)
        all_results.extend(results)

        print(f"  Candidates with declared rights/license: {len(results)}")
        time.sleep(0.3)

    columns = [
        "category",
        "identifier",
        "title",
        "license_url",
        "rights_information",
        "public_date",
        "review_status",
    ]

    with OUTPUT_PATH.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(all_results)

    print("\nSearch completed.")
    print(f"Candidates found: {len(all_results)}")
    print(f"Report saved to: {OUTPUT_PATH}")
    print("Important: a declared license is not proof of permission.")
    print("Review the license terms and actual video content before reuse.")


if __name__ == "__main__":
    main()
