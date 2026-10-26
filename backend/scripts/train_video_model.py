"""
GenreAI: Train and evaluate the frame-based video classifier.

Expected dataset structure:
    datasets/
        video/
            cooking/
                cooking1.mp4
                cooking2.mp4
            dancing/
                dancing1.mp4
                dancing2.mp4
            sports/
            education/
            kids_cartoon/
            traveling/

The model uses a frozen MobileNetV2 backbone to extract features
from video frames and trains a classification head on those features.

IMPORTANT:
- This script does not download training videos.
- --download-backbone downloads pretrained ImageNet weights only.
- The model classifies sampled frames, not video motion or audio.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app.config import get_settings
from app.errors import AppError
from app.ml import dataset as ds
from app.ml import video_features as vf
from app.ml.evaluation import classification_metrics, write_report
from app.ml.video_model import (
    BACKBONE_NAME,
    BACKBONE_WEIGHTS_FILE,
    build_backbone,
    build_head,
)
from app.services.prediction_service import VIDEO_FILES, VIDEO_NAME


# ---------------------------------------------------------
# 1. COMMAND-LINE ARGUMENTS
# ---------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train the GenreAI video classification model."
    )

    parser.add_argument(
        "--dataset-dir",
        type=Path,
        required=True,
        help="Path to the labelled video dataset.",
    )

    parser.add_argument(
        "--frames-per-video",
        type=int,
        default=16,
        help="Number of frames sampled from each video.",
    )

    parser.add_argument(
        "--epochs",
        type=int,
        default=50,
        help="Maximum training epochs.",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=64,
        help="Training batch size.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility.",
    )

    parser.add_argument(
        "--val-fraction",
        type=float,
        default=0.15,
        help="Fraction of videos reserved for validation.",
    )

    parser.add_argument(
        "--test-fraction",
        type=float,
        default=0.15,
        help="Fraction of videos reserved for testing.",
    )

    parser.add_argument(
        "--download-backbone",
        action="store_true",
        help="Allow downloading pretrained ImageNet MobileNetV2 weights.",
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Check the dataset without training the model.",
    )

    return parser.parse_args()


# ---------------------------------------------------------
# 2. VALIDATE TRAINING SETTINGS
# ---------------------------------------------------------

def validate_arguments(args: argparse.Namespace) -> None:
    if args.frames_per_video < 1:
        raise ValueError("--frames-per-video must be at least 1.")

    if args.epochs < 1:
        raise ValueError("--epochs must be at least 1.")

    if args.batch_size < 1:
        raise ValueError("--batch-size must be at least 1.")

    if not 0 < args.val_fraction < 1:
        raise ValueError("--val-fraction must be between 0 and 1.")

    if not 0 < args.test_fraction < 1:
        raise ValueError("--test-fraction must be between 0 and 1.")

    if args.val_fraction + args.test_fraction >= 1:
        raise ValueError(
            "Validation and test fractions must add up to less than 1."
        )


# ---------------------------------------------------------
# 3. CHECK THE DATASET
# ---------------------------------------------------------

def check_dataset(dataset_dir: Path):
    print("== 1/6 Checking dataset ==")

    dataset_dir = dataset_dir.expanduser().resolve()

    if not dataset_dir.exists():
        raise FileNotFoundError(
            f"Dataset directory does not exist: {dataset_dir}"
        )

    if not dataset_dir.is_dir():
        raise NotADirectoryError(
            f"Dataset path is not a directory: {dataset_dir}"
        )

    print(f"Dataset location: {dataset_dir}")

    info = ds.discover_dataset(
        dataset_dir,
        ds.TRAIN_VIDEO_EXTENSIONS,
        "video",
    )

    if len(info.classes) < 2:
        raise ValueError(
            "At least two categories containing videos are required."
        )

    if not info.counts:
        raise ValueError("No labelled video categories were found.")

    total_videos = sum(info.counts.values())

    print("\nVideos found by category:")

    for category, count in info.counts.items():
        print(f"  {category:<20} {count} videos")

    print(f"\nTotal videos: {total_videos}")
    print(f"Categories: {len(info.classes)}")

    for warning in info.warnings:
        print(f"WARNING: {warning}")

    if total_videos == 0:
        raise ValueError(
            "No videos found. Add video files to your category folders."
        )

    smallest_class = min(info.counts.values())

    if smallest_class < 5:
        print(
            "\nWARNING: Some categories contain fewer than five videos."
        )
        print(
            "Collect more videos before training for a more useful evaluation."
        )

    if smallest_class < 30:
        print(
            "WARNING: Fewer than approximately 30 videos exist "
            "in at least one category. Results may be unreliable."
        )

    return info


# ---------------------------------------------------------
# 4. EXTRACT FEATURES FROM VIDEO FRAMES
# ---------------------------------------------------------

def embed_split(items, backbone, n_frames):
    """
    Extract MobileNetV2 features from sampled frames.

    Returns:
        embeddings: frame feature vectors
        labels: category label for each frame
        video_indices: video index associated with each frame
        used_items: successfully processed videos and labels
    """

    embeddings = []
    labels = []
    video_indices = []
    used_items = []

    total = len(items)

    for number, (path, label) in enumerate(items, start=1):

        try:
            frames = vf.sample_frames(path, n_frames)

            if frames is None or len(frames) == 0:
                print(f"SKIPPED {path.name}: no frames extracted.")
                continue

            processed_frames = vf.preprocess_for_mobilenet(frames)

            features = np.asarray(
                backbone(processed_frames, training=False)
            )

            if features.ndim != 2 or features.shape[0] == 0:
                print(f"SKIPPED {path.name}: invalid feature output.")
                continue

            video_index = len(used_items)

            used_items.append((path, label))
            embeddings.append(features)

            labels.extend([label] * len(features))
            video_indices.extend([video_index] * len(features))

        except AppError as exc:
            print(f"SKIPPED {path.name}: {exc.message}")

        if number % 10 == 0 or number == total:
            print(f"  Processed {number}/{total} videos")

    if not embeddings:
        raise RuntimeError(
            "No usable videos were found in this dataset split. "
            "Check the video files and video decoding dependencies."
        )

    return (
        np.concatenate(embeddings, axis=0),
        np.asarray(labels),
        np.asarray(video_indices),
        used_items,
    )


# ---------------------------------------------------------
# 5. SAVE LABELS AND MODEL METADATA
# ---------------------------------------------------------

def save_model_metadata(
    output_dir: Path,
    classes,
    videos,
    seed: int,
    frames_per_video: int,
    tensorflow_version: str,
) -> None:

    display_names = [ds.display_name(category) for category in classes]

    labels_path = output_dir / VIDEO_FILES["labels"]

    labels_path.write_text(
        json.dumps(
            {
                "classes": list(classes),
                "display_names": display_names,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    metadata = {
        "model_name": VIDEO_NAME,
        "trained_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ),
        "tensorflow_version": tensorflow_version,
        "backbone": BACKBONE_NAME,
        "backbone_weights_origin": (
            "ImageNet pretrained generic image features"
        ),
        "frame_size": vf.FRAME_SIZE,
        "frames_per_video": frames_per_video,
        "seed": seed,
        "videos": videos,
        "limitations": [
            "The model uses sampled video frames.",
            "The model does not directly analyse motion or audio.",
            "The backbone is pretrained on general ImageNet images.",
            "Performance depends on the quality and size of the labelled dataset.",
        ],
    }

    metadata_path = output_dir / VIDEO_FILES["metadata"]

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )


# ---------------------------------------------------------
# 6. MAIN TRAINING PIPELINE
# ---------------------------------------------------------

def main() -> int:

    args = parse_args()

    try:
        validate_arguments(args)

        settings = get_settings()

        # STEP 1: DATASET CHECK

        info = check_dataset(args.dataset_dir)

        if args.check_only:
            print("\nDataset check completed successfully.")
            print("No model training was performed.")
            return 0

        # Prevent a misleading training run on an extremely small dataset.

        if min(info.counts.values()) < 5:
            print(
                "\nERROR: At least five videos per category are required "
                "by this training script."
            )
            print(
                "Add more videos to each category, then rerun the script."
            )
            return 1

        # STEP 2: PREPARE MODEL DIRECTORY

        output_dir = settings.models_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        backbone_weights = output_dir / BACKBONE_WEIGHTS_FILE

        if (
            not backbone_weights.is_file()
            and not args.download_backbone
        ):
            print("\nERROR: Pretrained backbone weights were not found.")
            print(
                "Run again with --download-backbone to allow downloading "
                "the ImageNet MobileNetV2 weights."
            )
            return 1

        # STEP 3: SPLIT VIDEOS BEFORE FRAME EXTRACTION

        print("\n== 2/6 Splitting dataset by video ==")

        train_items, val_items, test_items = ds.split_items(
            info.items,
            args.val_fraction,
            args.test_fraction,
            args.seed,
        )

        print(f"Training videos:   {len(train_items)}")
        print(f"Validation videos:  {len(val_items)}")
        print(f"Testing videos:    {len(test_items)}")

        if not train_items or not val_items or not test_items:
            print(
                "\nERROR: One of the dataset splits is empty. "
                "Add more videos or adjust the split fractions."
            )
            return 1

        # STEP 4: LOAD MOBILE NET V2

        print("\n== 3/6 Loading MobileNetV2 backbone ==")

        import tensorflow as tf

        tf.keras.utils.set_random_seed(args.seed)

        if backbone_weights.is_file():

            backbone = build_backbone(
                weights_file=backbone_weights
            )

            print("Loaded saved backbone weights.")

        else:

            backbone = build_backbone(
                download_imagenet=True
            )

            backbone.save_weights(str(backbone_weights))

            print(
                f"Downloaded and saved backbone weights: "
                f"{backbone_weights}"
            )

        # STEP 5: EXTRACT VIDEO FEATURES

        print("\n== 4/6 Extracting frame features ==")

        print("\nTraining split:")
        x_train, y_train, _, used_train = embed_split(
            train_items,
            backbone,
            args.frames_per_video,
        )

        print("\nValidation split:")
        x_val, y_val, _, used_val = embed_split(
            val_items,
            backbone,
            args.frames_per_video,
        )

        print("\nTesting split:")
        x_test, y_test, test_video_indices, used_test = embed_split(
            test_items,
            backbone,
            args.frames_per_video,
        )

        print("\nFeature extraction completed.")

        print(f"Training frame features:   {len(x_train)}")
        print(f"Validation frame features: {len(x_val)}")
        print(f"Testing frame features:    {len(x_test)}")

        # STEP 6: TRAIN CLASSIFICATION HEAD

        print("\n== 5/6 Training classification head ==")

        head = build_head(len(info.classes))

        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=8,
                restore_best_weights=True,
            ),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor="val_loss",
                factor=0.5,
                patience=3,
                min_lr=1e-5,
            ),
        ]

        head.fit(
            x_train,
            y_train,
            validation_data=(x_val, y_val),
            epochs=args.epochs,
            batch_size=args.batch_size,
            callbacks=callbacks,
            verbose=2,
        )

        # SAVE TRAINED MODEL

        head_path = output_dir / VIDEO_FILES["head"]

        head.save(head_path)

        videos_metadata = {
            "train": len(used_train),
            "validation": len(used_val),
            "test": len(used_test),
        }

        save_model_metadata(
            output_dir=output_dir,
            classes=info.classes,
            videos=videos_metadata,
            seed=args.seed,
            frames_per_video=args.frames_per_video,
            tensorflow_version=tf.__version__,
        )

        print(f"\nSaved trained classification head: {head_path}")

        # STEP 7: EVALUATE HELD-OUT TEST VIDEOS

        print("\n== 6/6 Evaluating test videos ==")

        frame_probabilities = np.asarray(
            head(x_test, training=False)
        )

        # Average frame predictions to obtain one prediction per video.

        video_probabilities = np.stack(
            [
                frame_probabilities[
                    test_video_indices == index
                ].mean(axis=0)
                for index in range(len(used_test))
            ]
        )

        true_video_labels = np.asarray(
            [label for _, label in used_test]
        )

        predicted_video_labels = video_probabilities.argmax(axis=1)

        predicted_frame_labels = frame_probabilities.argmax(axis=1)

        display_names = [
            ds.display_name(category)
            for category in info.classes
        ]

        video_metrics = classification_metrics(
            true_video_labels,
            predicted_video_labels,
            display_names,
        )

        frame_metrics = classification_metrics(
            y_test,
            predicted_frame_labels,
            display_names,
        )

        report = {
            "model_name": VIDEO_NAME,
            "primary_level": {
                "name": (
                    "Video-level evaluation using averaged frame predictions"
                ),
                "metrics": video_metrics,
            },
            "secondary_level": {
                "name": "Frame-level evaluation",
                "metrics": frame_metrics,
            },
            "dataset": {
                "classes": display_names,
                "video_counts": dict(info.counts),
                "seed": args.seed,
                "videos": videos_metadata,
            },
            "limitations": [
                "Predictions are based on sampled frames.",
                "Motion and audio are not directly analysed.",
                "The MobileNetV2 backbone uses generic image features.",
                "Small or unbalanced datasets can produce unreliable metrics.",
            ],
        }

        settings.reports_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        json_report = settings.reports_dir / "video_evaluation.json"
        markdown_report = settings.reports_dir / "video_evaluation.md"

        write_report(
            report,
            json_report,
            markdown_report,
        )

        print("\nVIDEO TRAINING COMPLETED SUCCESSFULLY")

        print(
            f"Video-level accuracy: "
            f"{video_metrics['accuracy']:.3f}"
        )

        print(
            f"Video-level macro-F1: "
            f"{video_metrics['macro_f1']:.3f}"
        )

        print(f"\nModel saved to: {head_path}")
        print(f"Evaluation JSON: {json_report}")
        print(f"Evaluation report: {markdown_report}")

        return 0

    except (ValueError, FileNotFoundError, NotADirectoryError) as exc:
        print(f"\nERROR: {exc}")
        return 1

    except Exception as exc:
        print(f"\nTRAINING FAILED: {exc}")
        print(
            "Check the error message and confirm that your dataset, "
            "dependencies, and model configuration are correct."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())