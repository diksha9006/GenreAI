
"""Model artifact discovery, lazy loading and result formatting.

The music model is considered ready only when its required artifacts exist.
The video model uses a pretrained CLIP zero-shot classifier and does not
require a custom video training dataset.
"""

from __future__ import annotations

import importlib.util
import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.config import get_settings
from app.errors import ModelLoadError, ModelNotReadyError
from app.ml import audio_features as af
from app.ml.video_features import FRAME_SIZE
from app.schemas import ClassScore, ModelStatus
from app.services.video_clip_classifier import (
    VIDEO_CATEGORIES,
    VideoClassifierError,
    get_classifier,
)


CONFIDENCE_NOTE = (
    "Confidence is the model's own normalised score. It is not necessarily "
    "the probability that the prediction is correct - models can be "
    "confidently wrong, especially on audio or video unlike the data "
    "they were trained on."
)


MUSIC_FILES = {
    "model": "music_genre_cnn.keras",
    "labels": "music_labels.json",
    "metadata": "music_metadata.json",
}

# Retained for compatibility with the legacy MobileNetV2 implementation.
# The active video classifier uses pretrained CLIP instead.
VIDEO_FILES = {
    "head": "video_genre_head.keras",
    "backbone": "video_backbone_mobilenetv2.weights.h5",
    "labels": "video_labels.json",
    "metadata": "video_metadata.json",
}

MUSIC_NAME = "GenreAI Mel-CNN (music)"
VIDEO_NAME = "GenreAI CLIP zero-shot classifier (video)"


TRAIN_MUSIC_HINT = (
    "Prepare the GTZAN dataset (see datasets/README.md), then from the "
    "backend folder run: "
    "python -m scripts.train_music_model --dataset-dir ..\\datasets\\gtzan"
)

TRAIN_VIDEO_HINT = (
    "The video classifier uses pretrained CLIP and does not require custom "
    "training. Check that torch, transformers, pillow, and opencv-python "
    "are installed and that the pretrained CLIP model can be loaded."
)


def tensorflow_available() -> bool:
    """Return whether TensorFlow is installed in the backend environment."""
    return importlib.util.find_spec("tensorflow") is not None


@dataclass
class ModelBundle:
    """Container for a loaded classification model and its metadata."""

    models: dict[str, Any]
    classes: list[str]
    display_names: list[str]
    metadata: dict[str, Any]

    @property
    def name(self) -> str:
        return str(self.metadata.get("model_name", "unnamed model"))


def _read_json(path: Path) -> dict | None:
    """Read a JSON file, returning None if it is missing or invalid."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _status(
    key: str,
    name: str,
    media_type: str,
    files: dict[str, str],
    hint: str,
) -> ModelStatus:
    """Check readiness of a model that depends on local artifacts."""
    models_dir = get_settings().models_dir

    missing = [
        filename
        for filename in files.values()
        if not (models_dir / filename).is_file()
    ]

    if missing:
        return ModelStatus(
            key=key,
            name=name,
            media_type=media_type,
            ready=False,
            status="not_trained",
            message=f"No trained model found. {hint}",
            genres=[],
            missing_artifacts=missing,
        )

    labels = _read_json(models_dir / files["labels"])

    if not labels or not labels.get("display_names"):
        return ModelStatus(
            key=key,
            name=name,
            media_type=media_type,
            ready=False,
            status="invalid_artifacts",
            message="The label file is unreadable. Re-run the training script.",
            genres=[],
            missing_artifacts=[],
        )

    if not tensorflow_available():
        return ModelStatus(
            key=key,
            name=name,
            media_type=media_type,
            ready=False,
            status="tensorflow_missing",
            message=(
                "TensorFlow is not installed in the backend environment "
                "(pip install -r requirements.txt)."
            ),
            genres=list(labels["display_names"]),
            missing_artifacts=[],
        )

    return ModelStatus(
        key=key,
        name=name,
        media_type=media_type,
        ready=True,
        status="ready",
        message="Trained model artifacts found.",
        genres=list(labels["display_names"]),
        missing_artifacts=[],
    )


def music_status() -> ModelStatus:
    """Check readiness of the music classification model."""
    return _status(
        "music",
        MUSIC_NAME,
        "audio",
        MUSIC_FILES,
        TRAIN_MUSIC_HINT,
    )


def video_status() -> ModelStatus:
    """Check readiness of the pretrained CLIP video classifier.

    Unlike the legacy MobileNetV2 classifier, CLIP does not require custom
    video model artifacts or TensorFlow.
    """
    classifier = get_classifier()

    try:
        # Load the pretrained model if it has not already been loaded.
        # The classifier caches its loaded model for subsequent calls.
        classifier.load()

    except VideoClassifierError as exc:
        # The ModelStatus schema uses existing status values, so map CLIP
        # dependency/model-loading errors to the available status values.
        status = (
            "tensorflow_missing"
            if exc.code == "dependency_missing"
            else "invalid_artifacts"
        )

        return ModelStatus(
            key="video",
            name=VIDEO_NAME,
            media_type="video",
            ready=False,
            status=status,
            message=str(exc),
            genres=list(VIDEO_CATEGORIES.keys()),
            missing_artifacts=[],
        )

    return ModelStatus(
        key="video",
        name=VIDEO_NAME,
        media_type="video",
        ready=True,
        status="ready",
        message=(
            "Pretrained CLIP model loaded successfully "
            f"({classifier.model_id})."
        ),
        genres=list(classifier.categories.keys()),
        missing_artifacts=[],
    )


_lock = threading.Lock()

_cache: dict[str, tuple[tuple, ModelBundle]] = {}


def _signature(files: dict[str, str]) -> tuple:
    """Return modification timestamps for the given model artifacts."""
    models_dir = get_settings().models_dir

    return tuple(
        (
            filename,
            (models_dir / filename).stat().st_mtime_ns,
        )
        for filename in files.values()
    )


def _ensure_ready(status: ModelStatus, hint: str) -> None:
    """Raise an error when a model is not ready."""
    if status.status == "ready":
        return

    raise ModelNotReadyError(
        f"The {status.key} model is not available: {status.message}",
        hint=hint,
    )


def get_music_bundle() -> ModelBundle:
    """Load and cache the trained music classification model."""
    _ensure_ready(music_status(), TRAIN_MUSIC_HINT)

    signature = _signature(MUSIC_FILES)

    with _lock:
        cached = _cache.get("music")

        if cached and cached[0] == signature:
            return cached[1]

        models_dir = get_settings().models_dir

        try:
            import tensorflow as tf

            labels = json.loads(
                (models_dir / MUSIC_FILES["labels"]).read_text(
                    encoding="utf-8"
                )
            )

            metadata = json.loads(
                (models_dir / MUSIC_FILES["metadata"]).read_text(
                    encoding="utf-8"
                )
            )

            preprocessing_settings = (
                metadata.get("sample_rate"),
                metadata.get("window_seconds"),
                metadata.get("n_mels"),
                metadata.get("n_fft"),
                metadata.get("hop_length"),
            )

            expected_settings = (
                af.SAMPLE_RATE,
                af.WINDOW_SECONDS,
                af.N_MELS,
                af.N_FFT,
                af.HOP_LENGTH,
            )

            if preprocessing_settings != expected_settings:
                raise ModelLoadError(
                    "This model was trained with different preprocessing "
                    "settings than the current code.",
                    hint="Re-train the model: " + TRAIN_MUSIC_HINT,
                )

            model = tf.keras.models.load_model(
                str(models_dir / MUSIC_FILES["model"]),
                compile=False,
            )

        except ModelLoadError:
            raise

        except Exception as exc:
            raise ModelLoadError(
                "The music model files could not be loaded.",
                hint="Re-train the model: " + TRAIN_MUSIC_HINT,
            ) from exc

        bundle = ModelBundle(
            models={"model": model},
            classes=labels["classes"],
            display_names=labels["display_names"],
            metadata=metadata,
        )

        _cache["music"] = (signature, bundle)

        return bundle


def get_video_bundle() -> ModelBundle:
    """Load the legacy MobileNetV2 video model.

    The active video prediction service uses CLIP directly. This function
    remains for compatibility with code that may still reference the older
    MobileNetV2 implementation.
    """
    _ensure_ready(
        _status(
            "video",
            "GenreAI MobileNetV2 frame classifier (legacy)",
            "video",
            VIDEO_FILES,
            TRAIN_VIDEO_HINT,
        ),
        TRAIN_VIDEO_HINT,
    )

    signature = _signature(VIDEO_FILES)

    with _lock:
        cached = _cache.get("video")

        if cached and cached[0] == signature:
            return cached[1]

        models_dir = get_settings().models_dir

        try:
            import tensorflow as tf

            from app.ml.video_model import build_backbone

            labels = json.loads(
                (models_dir / VIDEO_FILES["labels"]).read_text(
                    encoding="utf-8"
                )
            )

            metadata = json.loads(
                (models_dir / VIDEO_FILES["metadata"]).read_text(
                    encoding="utf-8"
                )
            )

            if metadata.get("frame_size") != FRAME_SIZE:
                raise ModelLoadError(
                    "Video model frame size does not match the current code.",
                    hint="Re-train the model: " + TRAIN_VIDEO_HINT,
                )

            backbone = build_backbone(
                weights_file=models_dir / VIDEO_FILES["backbone"]
            )

            head = tf.keras.models.load_model(
                str(models_dir / VIDEO_FILES["head"]),
                compile=False,
            )

        except ModelLoadError:
            raise

        except Exception as exc:
            raise ModelLoadError(
                "The video model files could not be loaded.",
                hint="Re-train the model: " + TRAIN_VIDEO_HINT,
            ) from exc

        bundle = ModelBundle(
            models={
                "backbone": backbone,
                "head": head,
            },
            classes=labels["classes"],
            display_names=labels["display_names"],
            metadata=metadata,
        )

        _cache["video"] = (signature, bundle)

        return bundle


_infer_lock = threading.Lock()


def run_in_batches(
    model,
    x: np.ndarray,
    batch_size: int = 32,
) -> np.ndarray:
    """Run forward passes in batches while serializing Keras inference."""
    outputs = []

    with _infer_lock:
        for index in range(0, len(x), batch_size):
            batch = x[index : index + batch_size]
            outputs.append(np.asarray(model(batch, training=False)))

    return np.concatenate(outputs)


def summarize(
    probs: np.ndarray,
    display_names: list[str],
) -> tuple[str, float, list[ClassScore], list[ClassScore]]:
    """Return the predicted genre, confidence, top three and ranked classes."""
    if probs.shape[0] != len(display_names):
        raise ModelLoadError(
            "Model output size does not match its label file.",
            hint="Re-train the model so the artifacts match.",
        )

    order = np.argsort(probs)[::-1]

    ranked = [
        ClassScore(
            genre=display_names[index],
            probability=round(float(probs[index]), 6),
        )
        for index in order
    ]

    return (
        ranked[0].genre,
        ranked[0].probability,
        ranked[:3],
        ranked,
    )
