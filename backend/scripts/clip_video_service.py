"""Zero-shot video classification using pretrained CLIP."""

from __future__ import annotations

import time
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from app.errors import InvalidMediaError, ProcessingLimitError
from app.config import get_settings
from app.schemas import ClassScore, PredictionResponse

MODEL_NAME = "openai/clip-vit-base-patch32"

CATEGORIES = [
    ("Cooking", "a video showing someone cooking or preparing food"),
    ("Dancing", "a video showing people dancing"),
    ("Sports", "a video showing a sports match or athletic activity"),
    ("Education", "an educational lesson or a teacher explaining a subject"),
    ("Kids Cartoon", "a children's animated cartoon"),
    ("Traveling", "a travel video showing tourist places and destinations"),
]

_model = None
_processor = None
_model_lock = Lock()


def _load_model():
    global _model, _processor

    with _model_lock:
        if _model is None:
            _processor = CLIPProcessor.from_pretrained(MODEL_NAME)
            _model = CLIPModel.from_pretrained(MODEL_NAME)
            _model.eval()

    return _model, _processor


def analyze_video_with_clip(path: Path, display_name: str) -> PredictionResponse:
    started = time.perf_counter()
    settings = get_settings()

    model, processor = _load_model()

    cap = cv2.VideoCapture(str(path))

    if not cap.isOpened():
        raise InvalidMediaError("The uploaded video could not be opened.")

    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if total_frames <= 0 or fps <= 0:
            raise InvalidMediaError("The uploaded video has no readable frames.")

        duration = total_frames / fps

        if duration > settings.max_video_seconds:
            raise ProcessingLimitError(
                f"Video is longer than the "
                f"{settings.max_video_seconds // 60}-minute limit."
            )

        # Sample up to eight frames spread throughout the video.
        positions = np.linspace(
            0, total_frames - 1, min(8, total_frames), dtype=int
        )

        frames = []

        for position in positions:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(position))
            ok, frame = cap.read()

            if ok:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(Image.fromarray(rgb))

    finally:
        cap.release()

    if not frames:
        raise InvalidMediaError("Could not extract readable frames from the video.")

    labels = [description for _, description in CATEGORIES]

    inputs = processor(
        text=labels,
        images=frames,
        return_tensors="pt",
        padding=True,
    )

    with torch.inference_mode():
        outputs = model(**inputs)
        frame_scores = outputs.logits_per_image.softmax(dim=1)

    # Average category scores across sampled frames.
    scores = frame_scores.mean(dim=0).cpu().numpy()
    order = np.argsort(scores)[::-1]

    ranked = [
        ClassScore(
            genre=CATEGORIES[int(i)][0],
            probability=round(float(scores[i]), 6),
        )
        for i in order
    ]

    return PredictionResponse(
        filename=display_name,
        media_type="video",
        modality="video_frames",
        predicted_genre=ranked[0].genre,
        confidence=ranked[0].probability,
        top_predictions=ranked[:3],
        probabilities=ranked,
        model_name="CLIP zero-shot video-frame classifier",
        processing_ms=int((time.perf_counter() - started) * 1000),
        details={
            "video_duration_seconds": round(duration, 2),
            "frames_analyzed": len(frames),
            "categories": [name for name, _ in CATEGORIES],
            "analysis_note": (
                "CLIP compares sampled frames with category descriptions. "
                "Scores are relative similarities, not calibrated probabilities. "
                "The model may misclassify ambiguous videos."
            ),
        },
        confidence_note=(
            "The displayed score is a relative CLIP similarity score, "
            "not a guarantee that the prediction is correct."
        ),
    )