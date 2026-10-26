
import csv
import time
from pathlib import Path

import requests

BASE_URL = "https://archive.org/metadata"

CSV_PATH = (
    Path(__file__).resolve().parents[1]
    / "reports"
    / "video_candidates.csv"
)

OUTPUT_PATH = (
    Path(__file__).resolve().parents[1]
    / "reports"
    / "verified_video_candidates.csv"
)

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}

session = requests.Session()
session.headers.update({
    "User-Agent": "GenreAI-Educational-Project/1.0"
})


def check_record(row):
    identifier = row["identifier"]
    metadata_url = f"{BASE_URL}/{identifier}"

    result = {
        **row,
        "video_files_found": 0,
        "video_file_names": "",
        "license_url": "",
        "rights_information": "",
        "license_status": "UNKNOWN",
        "verification_note": "",
    }

    try:
        response = session.get(metadata_url, timeout=30)
        response.raise_for_status()
        metadata = response.json()

        files = metadata.get("files", [])

        videos = [
            item for item in files
            if Path(item.get("name", "")).suffix.lower()
            in VIDEO_EXTENSIONS
            and not item.get("source") == "metadata"
        ]

        result["video_files_found"] = len(videos)
        result["video_file_names"] = "; ".join(
            item.get("name", "") for item in videos[:10]
        )

        details = metadata.get("metadata", {})

        license_url = details.get("licenseurl", "")
        rights = details.get("rights", "")

        result["license_url"] = str(license_url)
        result["rights_information"] = str(rights)

        if license_url:
            result["license_status"] = "REVIEW_REQUIRED"
            result["verification_note"] = (
                "License URL found; inspect its terms before reuse."
            )
        elif rights:
            result["license_status"] = "REVIEW_REQUIRED"
            result["verification_note"] = (
                "Rights information found; review before reuse."
            )
        else:
            result["verification_note"] = (
                "No clear license information found; do not assume permission."
            )

    except (requests.RequestException, ValueError) as error:
        result["verification_note"] = f"Metadata check failed: {error}"

    return result


def main():
    if not CSV_PATH.is_file():
        print(f"Candidate CSV not found: {CSV_PATH}")
        return

    with CSV_PATH.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        candidates = list(csv.DictReader(file))

    if not candidates:
        print("The candidate CSV contains no records.")
        return

    verified = []

    print(f"Checking {len(candidates)} candidate records...")

    for index, row in enumerate(candidates, start=1):
        print(
            f"[{index}/{len(candidates)}] "
            f"{row.get('category', 'unknown')}: "
            f"{row.get('title', 'Untitled')}"
        )

        verified.append(check_record(row))
        time.sleep(0.2)

    columns = list(verified[0].keys())

    with OUTPUT_PATH.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(verified)

    downloadable = sum(
        int(row["video_files_found"]) > 0
        for row in verified
    )

    print("\nVerification scan completed.")
    print(f"Records checked: {len(verified)}")
    print(f"Records with video files: {downloadable}")
    print(f"Results saved to: {OUTPUT_PATH}")
    print(
        "This scan does not establish that videos are correctly labelled "
        "or legally reusable."
    )


if __name__ == "__main__":
    main()
