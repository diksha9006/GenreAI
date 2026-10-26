"""Music genre inference for an uploaded audio file."""
from __future__ import annotations

import time
from pathlib import Path

import soundfile as sf

from app.config import get_settings
from app.errors import InvalidMediaError, ProcessingLimitError
from app.ml import audio_features as af
from app.schemas import PredictionResponse
from app.services import prediction_service as ps
from app.utils.ffmpeg import INSTALL_HINT, convert_audio_to_wav, ffmpeg_available


def _prepare_readable_audio(path: Path) -> tuple[Path, float]:
    """Return (file libsndfile can read, duration). Falls back to FFmpeg for tricky MP3s etc."""
    try:
        return path, float(sf.info(str(path)).duration)
    except Exception:  # noqa: BLE001
        pass
    if not ffmpeg_available():
        raise InvalidMediaError("The audio file could not be decoded.",
                                hint="It may be corrupt. For wider format support: " + INSTALL_HINT)
    converted = path.parent / "converted.wav"  # lives in the upload's temp dir (deleted afterwards)
    convert_audio_to_wav(path, converted, max_seconds=get_settings().max_audio_seconds)
    try:
        return converted, float(sf.info(str(converted)).duration)
    except Exception as exc:  # noqa: BLE001
        raise InvalidMediaError("The audio file could not be decoded.") from exc


def analyze_audio(path: Path, display_name: str) -> PredictionResponse:
    started = time.perf_counter()
    settings = get_settings()

    readable, duration = _prepare_readable_audio(path)
    if duration > settings.max_audio_seconds:
        raise ProcessingLimitError(f"Audio is longer than the {settings.max_audio_seconds // 60}-minute limit.")
    if duration < af.WINDOW_SECONDS:
        raise InvalidMediaError(f"Audio is too short: at least {af.WINDOW_SECONDS:.0f} seconds are required.")

    bundle = ps.get_music_bundle()  # raises a clear 503 error if not trained

    # Analyse a centred excerpt (like GTZAN's 30-second clips) rather than the whole song.
    analysis_s = float(settings.audio_analysis_seconds)
    offset = max(0.0, (duration - analysis_s) / 2.0)
    y = af.load_waveform(readable, offset=offset, duration=analysis_s)
    af.ensure_not_silent(y)

    windows = af.window_waveform(y, hop_seconds=settings.audio_inference_hop_seconds)
    x = af.normalize(af.windows_to_features(windows), bundle.metadata["norm_mean"], bundle.metadata["norm_std"])
    window_probs = ps.run_in_batches(bundle.models["model"], x)
    probs = window_probs.mean(axis=0)  # same aggregation used when evaluating on the test set

    genre, confidence, top3, ranked = ps.summarize(probs, bundle.display_names)
    return PredictionResponse(
        filename=display_name,
        media_type="audio",
        modality="audio",
        predicted_genre=genre,
        confidence=confidence,
        top_predictions=top3,
        probabilities=ranked,
        model_name=bundle.name,
        processing_ms=int((time.perf_counter() - started) * 1000),
        details={
            "total_duration_seconds": round(duration, 2),
            "analyzed_seconds": round(len(y) / af.SAMPLE_RATE, 2),
            "windows_analyzed": int(len(windows)),
            "window_seconds": af.WINDOW_SECONDS,
        },
        confidence_note=ps.CONFIDENCE_NOTE,
    )
