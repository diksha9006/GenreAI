"""Re-evaluate the saved music model on the saved test split (reproducible, no retraining).

    python -m scripts.evaluate_music_model --dataset-dir ..\\datasets\\gtzan
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from app.config import get_settings
from app.ml import audio_features as af
from app.ml import dataset as ds
from app.ml.evaluation import classification_metrics, write_report
from app.ml.music_training import aggregate_by_track, extract_split_features, predict_in_batches
from app.services.prediction_service import MUSIC_FILES, MUSIC_NAME


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset-dir", type=Path, required=True)
    args = p.parse_args()
    settings = get_settings()

    splits_path = settings.reports_dir / "music_splits.json"
    needed = [settings.models_dir / MUSIC_FILES[k] for k in ("model", "labels", "metadata")] + [splits_path]
    missing = [str(n.name) for n in needed if not n.is_file()]
    if missing:
        print(f"ERROR: missing {missing}. Train first: python -m scripts.train_music_model --dataset-dir <path>")
        return 1

    try:
        info = ds.discover_dataset(args.dataset_dir, ds.TRAIN_AUDIO_EXTENSIONS, "audio")
    except ds.DatasetError as exc:
        print(f"ERROR: {exc}")
        return 1
    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    if splits["classes"] != info.classes:
        print("ERROR: dataset classes differ from the ones used in training.")
        return 1
    meta = json.loads((settings.models_dir / MUSIC_FILES["metadata"]).read_text(encoding="utf-8"))
    labels = json.loads((settings.models_dir / MUSIC_FILES["labels"]).read_text(encoding="utf-8"))

    test_items = [(info.root / rel, int(y)) for rel, y in splits["test"]]
    absent = [str(pth.name) for pth, _ in test_items if not pth.is_file()]
    if absent:
        print(f"ERROR: test files not found in the dataset folder: {absent[:5]} ...")
        return 1

    import tensorflow as tf

    model = tf.keras.models.load_model(str(settings.models_dir / MUSIC_FILES["model"]), compile=False)
    print("Extracting test features ...")
    x, y_win, tids, used = extract_split_features(test_items, settings.audio_inference_hop_seconds)
    x = af.normalize(x, meta["norm_mean"], meta["norm_std"])
    win_probs = predict_in_batches(model, x)
    track_probs = aggregate_by_track(win_probs, tids, len(used))
    display = labels["display_names"]
    report = {
        "model_name": MUSIC_NAME,
        "primary_level": {"name": "per track (window predictions averaged - what the API does)",
                          "metrics": classification_metrics([y for _, y in used], track_probs.argmax(1), display)},
        "secondary_level": {"name": "per 3-second window",
                            "metrics": classification_metrics(y_win, win_probs.argmax(1), display)},
        "dataset": {"classes": display, "seed": splits["seed"], "test_tracks": len(used),
                    "smoke_test_only": bool(meta.get("smoke_test_only"))},
        "extra_limitations": ["GTZAN is small and has known duplicates/repeated artists; scores can be optimistic."],
    }
    write_report(report, settings.reports_dir / "music_evaluation.json", settings.reports_dir / "music_evaluation.md")
    m = report["primary_level"]["metrics"]
    print(f"Track-level accuracy {m['accuracy']:.3f}, macro-F1 {m['macro_f1']:.3f}. Report: {settings.reports_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
