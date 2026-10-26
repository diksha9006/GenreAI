
from pathlib import Path
import requests

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "datasets" / "video"

VIDEOS = [
    {
        "category": "education",
        "identifier": "Introduction_to_Light_and_Cosmology_",
        "filename": "IntroductionToLightCosmologyAndAstronomyKhanAcademy.mp4",
    },
    {
        "category": "traveling",
        "identifier": "MalaysiaHolidays",
        "filename": "Malaysia-holidays.mp4",
    },
]

session = requests.Session()
session.headers.update({
    "User-Agent": "GenreAI-Educational-Project/1.0"
})


def download_video(item):
    category_dir = DATASET_DIR / item["category"]
    category_dir.mkdir(parents=True, exist_ok=True)

    destination = category_dir / item["filename"]

    if destination.exists():
        print(f"Already exists; skipping: {destination}")
        return

    metadata_url = (
        f"https://archive.org/metadata/{item['identifier']}"
    )

    response = session.get(metadata_url, timeout=30)
    response.raise_for_status()
    metadata = response.json()

    license_url = metadata.get("metadata", {}).get(
        "licenseurl", ""
    )

    print(f"\nCandidate: {item['identifier']}")
    print(f"Declared license: {license_url}")

    if not license_url:
        print("Skipped: no declared license.")
        return

    files = metadata.get("files", [])
    matching_file = next(
        (
            file for file in files
            if file.get("name") == item["filename"]
        ),
        None,
    )

    if matching_file is None:
        print("Skipped: exact filename not found in metadata.")
        return

    size = int(matching_file.get("size", 0) or 0)
    max_size = 500 * 1024 * 1024

    if size <= 0 or size > max_size:
        print(f"Skipped: file size is unknown or exceeds 500 MB ({size}).")
        return

    print(
        "Before downloading, verify the item's license and provenance. "
        "This script checks metadata, not ownership."
    )

    confirm = input("Have you verified permission to reuse this file? (yes/no): ")
    if confirm.strip().lower() != "yes":
        print("Skipped pending rights review.")
        return

    file_url = (
        f"https://archive.org/download/"
        f"{item['identifier']}/{item['filename']}"
    )

    temporary = destination.with_suffix(destination.suffix + ".part")

    try:
        with session.get(
            file_url, stream=True, timeout=(20, 60)
        ) as download:
            download.raise_for_status()

            content_type = download.headers.get(
                "Content-Type", ""
            ).lower()

            if "text/html" in content_type:
                print("Skipped: server returned HTML, not a video.")
                return

            with temporary.open("wb") as output:
                for chunk in download.iter_content(1024 * 1024):
                    if chunk:
                        output.write(chunk)

        if not temporary.exists() or temporary.stat().st_size == 0:
            print("Download failed: empty file.")
            return

        temporary.replace(destination)
        print(f"Saved: {destination}")

    except requests.RequestException as error:
        print(f"Download failed: {error}")

    finally:
        if temporary.exists():
            temporary.unlink()


def main():
    for item in VIDEOS:
        try:
            download_video(item)
        except (requests.RequestException, ValueError) as error:
            print(f"Could not process {item['identifier']}: {error}")


if __name__ == "__main__":
    main()
