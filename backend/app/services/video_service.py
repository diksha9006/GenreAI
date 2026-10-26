
"""Video genre inference using pretrained CLIP zero-shot classification."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import HTTPException

from app.config import get_settings
from app.errors import InvalidMediaError, ProcessingLimitError
from app.ml import video_features as vf
from app.schemas import ClassScore, PredictionResponse
from app.services.video_clip_classifier import (
    get_classifier,
    VideoClassifierError,
)
from app.utils.ffmpeg import (
    ffmpeg_available,
    has_audio_stream,
    transcode_video_to_mp4,
)

VIDEO_NOTE = (
    "This classifier analyzes sampled video frames using pretrained CLIP. "
    "It does not analyze audio or explicitly model motion or time. "
    "Scores are relative CLIP similarity scores, not calibrated probabilities."
)


def _probe_with_fallback(path: Path) -> tuple[Path, vf.VideoInfo]:
    """Probe the video and re-encode it if OpenCV cannot read it."""
    try:
        return path, vf.probe_video(path)

    except InvalidMediaError:
        if not ffmpeg_available():
            raise

    converted = path.parent / "converted.mp4"

    transcode_video_to_mp4(
        path,
        converted,
        max_seconds=get_settings().max_video_seconds,
    )

    return converted, vf.probe_video(converted)


def analyze_video(path: Path, display_name: str) -> PredictionResponse:
    started = time.perf_counter()
    settings = get_settings()

    readable, info = _probe_with_fallback(path)

    if info.duration_seconds > settings.max_video_seconds:
        raise ProcessingLimitError(
            f"Video is longer than "
            f"{settings.max_video_seconds // 60}-minute limit."
        )

    try:
        classifier = get_classifier()

        result = classifier.classify(
            str(readable),
            top_k=len(classifier.categories),
            num_frames=settings.video_num_frames,
        )

    except VideoClassifierError as exc:
        raise HTTPException(
            status_code=exc.http_status,
            detail={
                "code": exc.code,
                "message": str(exc),
            },
        ) from exc

    ranked = result["top_predictions"]

    all_scores = [
        ClassScore(
            genre=item["category"],
            probability=item["score"],
        )
        for item in ranked
    ]

    top_three = all_scores[:3]

    return PredictionResponse(
        filename=display_name,
        media_type="video",
        modality="video_frames",
        predicted_genre=result["predicted_category"],
        confidence=result["score"],
        top_predictions=top_three,
        probabilities=all_scores,
        model_name=result["model"],
        processing_ms=int(
            (time.perf_counter() - started) * 1000
        ),
        details={
            "video_duration_seconds": round(
                info.duration_seconds, 2
            ),
            "frames_analyzed": result["frames_analyzed"],
            "frame_size": vf.FRAME_SIZE,
            "audio_track_present": has_audio_stream(path),
            "audio_track_analyzed": False,
            "analysis_note": VIDEO_NOTE,
            "score_type": result["score_type"],
            "score_note": result["score_note"],
        },
        confidence_note=result["score_note"],
    )
