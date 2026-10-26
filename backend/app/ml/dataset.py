"""Dataset discovery, validation and track-level splitting (used by the training scripts).

Splitting is done on whole FILES (tracks/videos) BEFORE any windows or frames are created,
so segments of one recording can never appear in both the training and the test set.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from sklearn.model_selection import train_test_split

GTZAN_CLASSES = {"blues", "classical", "country", "disco", "hiphop", "jazz", "metal", "pop", "reggae", "rock"}
DISPLAY_NAMES = {"hiphop": "Hip-hop"}
MIN_FILES_PER_CLASS = 10  # below this a stratified train/val/test split is not possible

TRAIN_AUDIO_EXTENSIONS = {".wav", ".au", ".mp3", ".flac"}
TRAIN_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}


def display_name(raw: str) -> str:
    return DISPLAY_NAMES.get(raw.lower(), raw.replace("_", " ").replace("-", " ").title())


@dataclass
class DatasetInfo:
    root: Path
    classes: list[str]
    items: list[tuple[Path, int]]  # (file, class_index)
    counts: dict[str, int]
    warnings: list[str] = field(default_factory=list)


class DatasetError(Exception):
    """Raised when a dataset is missing or unusable. The message tells the user how to fix it."""


def _class_dirs(folder: Path, extensions: set[str]) -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    if not folder.is_dir():
        return found
    for sub in sorted(p for p in folder.iterdir() if p.is_dir()):
        files = sorted(f for f in sub.iterdir() if f.is_file() and f.suffix.lower() in extensions)
        if files:
            found[sub.name] = files
    return found


def discover_dataset(root: Path, extensions: set[str], kind: str) -> DatasetInfo:
    """Find '<root>/<class>/<files>' (also looks inside common GTZAN sub-folders)."""
    root = Path(root)
    if not root.exists():
        raise DatasetError(
            f"Dataset folder not found: {root}\nSee datasets/README.md for where to get and extract the data."
        )
    candidates = [root, root / "genres_original", root / "Data" / "genres_original", root / "genres"]
    classes_found: dict[str, list[Path]] = {}
    used = root
    for cand in candidates:
        found = _class_dirs(cand, extensions)
        if len(found) >= 2:
            classes_found, used = found, cand
            break
    if not classes_found:
        raise DatasetError(
            f"No class folders with {kind} files found under {root}.\n"
            f"Expected layout: {root}{'/'}<class_name>{'/'}<file>  (at least 2 classes)."
        )

    warnings: list[str] = []
    names = sorted(classes_found)
    if kind == "audio":
        missing = GTZAN_CLASSES - {n.lower() for n in names}
        extra = {n.lower() for n in names} - GTZAN_CLASSES
        if missing:
            warnings.append(f"Not a complete GTZAN layout - missing classes: {sorted(missing)}")
        if extra:
            warnings.append(f"Folders that are not GTZAN genres (will be used as classes): {sorted(extra)}")

    too_small = {n: len(f) for n, f in classes_found.items() if len(f) < MIN_FILES_PER_CLASS}
    if too_small:
        raise DatasetError(
            f"Each class needs at least {MIN_FILES_PER_CLASS} files for a train/validation/test split. Too small: {too_small}"
        )

    items = [(f, idx) for idx, n in enumerate(names) for f in classes_found[n]]
    counts = {n: len(classes_found[n]) for n in names}
    sizes = sorted(counts.values())
    if sizes[-1] > 2 * sizes[0]:
        warnings.append(f"Class imbalance: file counts range from {sizes[0]} to {sizes[-1]}.")
    return DatasetInfo(used, names, items, counts, warnings)


def split_items(
    items: list[tuple[Path, int]], val_fraction: float, test_fraction: float, seed: int
) -> tuple[list, list, list]:
    """Stratified track-level split into (train, val, test)."""
    labels = [y for _, y in items]
    trainval, test = train_test_split(items, test_size=test_fraction, stratify=labels, random_state=seed)
    labels_tv = [y for _, y in trainval]
    train, val = train_test_split(
        trainval, test_size=val_fraction / (1.0 - test_fraction), stratify=labels_tv, random_state=seed
    )
    return train, val, test
