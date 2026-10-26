"""Train the music genre CNN on GTZAN-style data.

Run from the backend folder:
    python -m scripts.train_music_model --dataset-dir ..\\datasets\\gtzan

Validate the dataset without training:
    python -m scripts.train_music_model --dataset-dir ..\\datasets\\gtzan --check-only

Run a short test:
    python -m scripts.train_music_model --dataset-dir ..\\datasets\\gtzan --epochs 3

Nothing is downloaded by this script.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app.config import get_settings
from app.ml import audio_features as af
from app.ml import dataset as ds
from app.ml.evaluation import classification_metrics, write_report
from app.ml.music_training import (
    aggregate_by_track,
    extract_split_features,
    predict_in_batches,
)
from app.services.prediction_service import MUSIC_FILES, MUSIC_NAME


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--dataset-dir",
        type=Path,
        required=True,
        help="Folder containing one sub-folder per genre",
    )

    parser.add_argument("--epochs", type=int, default=60)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--val-fraction", type=float, default=0.15)
    parser.add_argument("--test-fraction", type=float, default=0.15)

    parser.add_argument(
        "--train-hop-seconds",
        type=float,
        default=3.0,
        help="Window hop for training data",
    )

    parser.add_argument(
        "--max-files-per-class",
        type=int,
        default=None,
        help="Limit files per genre for a quick smoke test only",
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate the dataset and exit without training",
    )

    return parser.parse_args()


def check_readable(items):
    """Remove audio files that cannot be opened or are too short."""
    import soundfile as sf

    good = []

    for path, label in items:
        try:
            duration = sf.info(str(path)).duration

            if duration >= af.WINDOW_SECONDS:
                good.append((path, label))
            else:
                print(
                    f"  SKIPPED (shorter than "
                    f"{af.WINDOW_SECONDS:.0f}s): {path.name}"
                )

        except Exception as exc:
            print(
                f"  SKIPPED (unreadable): "
                f"{path.name} ({type(exc).__name__})"
            )

    return good


def main() -> int:
    args = parse_args()
    settings = get_settings()

    if args.epochs < 1:
        print("ERROR: --epochs must be at least 1.")
        return 1

    if args.batch_size < 1:
        print("ERROR: --batch-size must be at least 1.")
        return 1

    # ---------------------------------------------------------
    # STEP 1: Check the dataset
    # ---------------------------------------------------------

    print("== 1/6 Checking dataset ==")

    try:
        info = ds.discover_dataset(
            args.dataset_dir,
            ds.TRAIN_AUDIO_EXTENSIONS,
            "audio",
        )
    except ds.DatasetError as exc:
        print(f"ERROR: {exc}")
        return 1

    print(f"  Using: {info.root}")

    for name, count in info.counts.items():
        print(f"  {name:<12} {count} files")

    for warning in info.warnings:
        print(f"  WARNING: {warning}")

    items = info.items

    if args.max_files_per_class:
        if args.max_files_per_class < 1:
            print("ERROR: --max-files-per-class must be positive.")
            return 1

        items = [
            item
            for class_index in range(len(info.classes))
            for item in [
                entry
                for entry in info.items
                if entry[1] == class_index
            ][: args.max_files_per_class]
        ]

        print(
            f"  NOTE: Limited to {args.max_files_per_class} "
            "files per class. This is a smoke test only."
        )

    items = check_readable(items)

    print(f"  {len(items)} usable files")

    if not items:
        print("ERROR: No usable audio files were found.")
        return 1

    if args.check_only:
        print("Dataset check finished. No training was performed.")
        return 0

    # ---------------------------------------------------------
    # STEP 2: Split data by track
    # ---------------------------------------------------------

    print("== 2/6 Splitting by TRACK ==")

    train, val, test = ds.split_items(
        items,
        args.val_fraction,
        args.test_fraction,
        args.seed,
    )

    if not train or not val or not test:
        print("ERROR: The dataset split produced an empty partition.")
        return 1

    print(
        f"  train={len(train)} "
        f"val={len(val)} "
        f"test={len(test)} tracks "
        f"(seed={args.seed})"
    )

    # ---------------------------------------------------------
    # STEP 3: Extract audio features
    # ---------------------------------------------------------

    print("== 3/6 Extracting log-mel features ==")

    print("  Extracting training features...")
    x_tr, y_tr, _, _ = extract_split_features(
        train,
        args.train_hop_seconds,
    )

    print("  Extracting validation features...")
    x_va, y_va, _, _ = extract_split_features(
        val,
        args.train_hop_seconds,
    )

    print("  Extracting test features...")
    x_te, y_te, tid_te, test_used = extract_split_features(
        test,
        settings.audio_inference_hop_seconds,
    )

    if len(x_tr) == 0 or len(x_va) == 0 or len(x_te) == 0:
        print("ERROR: Feature extraction produced an empty dataset.")
        return 1

    # Use training data only to calculate normalization statistics.
    mean = float(x_tr.mean())
    std = float(x_tr.std())

    if not np.isfinite(mean) or not np.isfinite(std) or std <= 0:
        print("ERROR: Invalid feature normalization statistics.")
        return 1

    x_tr, x_va, x_te = (
        af.normalize(array, mean, std)
        for array in (x_tr, x_va, x_te)
    )

    print(
        f"  Windows: train={len(x_tr)} "
        f"val={len(x_va)} test={len(x_te)}"
    )

    # ---------------------------------------------------------
    # STEP 4: Configure and train the model
    # ---------------------------------------------------------

    print("== 4/6 Training ==")

    import tensorflow as tf

    from app.ml.audio_model import build_music_cnn

    tf.keras.utils.set_random_seed(args.seed)

    model = build_music_cnn(n_classes=len(info.classes))

    # Create the output folder before training begins.
    out = settings.models_dir
    out.mkdir(parents=True, exist_ok=True)

    settings.reports_dir.mkdir(parents=True, exist_ok=True)

    display = [
        ds.display_name(class_name)
        for class_name in info.classes
    ]

    model_path = out / MUSIC_FILES["model"]
    labels_path = out / MUSIC_FILES["labels"]
    metadata_path = out / MUSIC_FILES["metadata"]

    # Save the class labels before training starts.
    # The website needs these to interpret the model's predictions.
    labels_data = {
        "classes": info.classes,
        "display_names": display,
    }

    labels_path.write_text(
        json.dumps(labels_data, indent=2),
        encoding="utf-8",
    )

    # Save preliminary metadata so the normalization statistics
    # are available even if training is interrupted.
    metadata = {
        "model_name": MUSIC_NAME,
        "trained_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ),
        "tensorflow_version": tf.__version__,
        "dataset_name": "GTZAN-style folder dataset",
        "sample_rate": af.SAMPLE_RATE,
        "window_seconds": af.WINDOW_SECONDS,
        "n_mels": af.N_MELS,
        "n_fft": af.N_FFT,
        "hop_length": af.HOP_LENGTH,
        "input_shape": list(af.INPUT_SHAPE),
        "norm_mean": mean,
        "norm_std": std,
        "seed": args.seed,
        "tracks": {
            "train": len(train),
            "val": len(val),
            "test": len(test_used),
        },
        "epochs_run": 0,
        "training_complete": False,
        "smoke_test_only": bool(args.max_files_per_class),
    }

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    # IMPORTANT:
    # Save the best model after each improvement in validation loss.
    # This helps preserve progress if later epochs are interrupted.
    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(model_path),
            monitor="val_loss",
            save_best_only=True,
            save_weights_only=False,
            verbose=1,
        ),

        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
            verbose=1,
        ),

        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=3,
            min_lr=1e-5,
            verbose=1,
        ),
    ]

    print(f"  Maximum epochs: {args.epochs}")
    print(f"  Batch size: {args.batch_size}")
    print(f"  Checkpoint path: {model_path}")
    print("  The best model will be saved during training.")

    history = model.fit(
        x_tr,
        y_tr,
        validation_data=(x_va, y_va),
        epochs=args.epochs,
        batch_size=args.batch_size,
        callbacks=callbacks,
        verbose=2,
    )

    # Save the best weights restored by EarlyStopping.
    # This is also the path expected by the existing application.
    print("== 5/6 Saving final model ==")

    model.save(model_path)

    # Update metadata after successful training.
    metadata.update(
        {
            "trained_at": datetime.now(timezone.utc).isoformat(
                timespec="seconds"
            ),
            "epochs_run": len(history.history["loss"]),
            "training_complete": True,
        }
    )

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    history_path = settings.reports_dir / "music_training_history.json"

    history_path.write_text(
        json.dumps(
            {
                key: [float(value) for value in values]
                for key, values in history.history.items()
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # Save the exact test split to make evaluation reproducible.
    splits_path = settings.reports_dir / "music_splits.json"

    splits_path.write_text(
        json.dumps(
            {
                "classes": info.classes,
                "seed": args.seed,
                "test": [
                    [
                        str(path.relative_to(info.root)).replace("\\", "/"),
                        int(label),
                    ]
                    for path, label in test_used
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # ---------------------------------------------------------
    # STEP 6: Evaluate on held-out test tracks
    # ---------------------------------------------------------

    print("== 6/6 Evaluating on held-out TEST tracks ==")

    win_probs = predict_in_batches(model, x_te)

    track_probs = aggregate_by_track(
        win_probs,
        tid_te,
        len(test_used),
    )

    y_tracks = np.asarray(
        [label for _, label in test_used]
    )

    report = {
        "model_name": MUSIC_NAME,

        "primary_level": {
            "name": (
                "per track "
                "(window predictions averaged - what the API does)"
            ),
            "metrics": classification_metrics(
                y_tracks,
                track_probs.argmax(axis=1),
                display,
            ),
        },

        "secondary_level": {
            "name": "per 3-second window",
            "metrics": classification_metrics(
                y_te,
                win_probs.argmax(axis=1),
                display,
            ),
        },

        "dataset": {
            "classes": display,
            "file_counts": info.counts,
            "seed": args.seed,
            "tracks": metadata["tracks"],
            "smoke_test_only": metadata["smoke_test_only"],
        },

        "extra_limitations": [
            (
                "GTZAN has only 100 tracks per genre, contains some "
                "repeated artists and a few damaged or duplicated files, "
                "so test scores can be optimistic compared with unseen music."
            )
        ],
    }

    write_report(
        report,
        settings.reports_dir / "music_evaluation.json",
        settings.reports_dir / "music_evaluation.md",
    )

    metrics = report["primary_level"]["metrics"]

    print(
        f"  Track-level test accuracy: {metrics['accuracy']:.3f}"
    )
    print(
        f"  Track-level macro-F1: {metrics['macro_f1']:.3f}"
    )
    print(f"  Report written to {settings.reports_dir}")
    print(f"  Model saved to {model_path}")

    if metadata["smoke_test_only"]:
        print(
            "  WARNING: This was a smoke test. "
            "The evaluation numbers are not meaningful."
        )

    print("Training and evaluation completed successfully.")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(
            "\nTraining interrupted. "
            "If a checkpoint was already saved, it may still be available."
        )
        sys.exit(130)