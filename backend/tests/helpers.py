"""Synthetic test media and TEST-ONLY artifacts (importable without FastAPI)."""
import io
import json
from pathlib import Path

import numpy as np
import pytest


def make_wav_bytes(seconds: float = 4.0, sr: int = 22050, freq: float = 440.0) -> bytes:
    sf = pytest.importorskip("soundfile")
    t = np.arange(int(seconds * sr)) / sr
    y = 0.4 * np.sin(2 * np.pi * freq * t) + 0.05 * np.random.default_rng(0).standard_normal(len(t))
    buf = io.BytesIO()
    sf.write(buf, y.astype(np.float32), sr, format="WAV")
    return buf.getvalue()


def make_avi_bytes(tmp_path: Path, frames: int = 30, fps: int = 10) -> bytes:
    cv2 = pytest.importorskip("cv2")
    path = tmp_path / "synthetic.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (64, 48))
    for i in range(frames):
        frame = np.full((48, 64, 3), (i * 8) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return path.read_bytes()


def write_fake_music_artifacts(models_dir: Path):
    """TEST-ONLY: a randomly initialised tiny CNN, used to exercise the inference path.
    It is NOT a trained genre model and its predictions are meaningless."""
    from app.ml import audio_features as af
    from app.ml.audio_model import build_music_cnn
    from app.services.prediction_service import MUSIC_FILES

    classes = ["blues", "jazz", "rock"]
    model = build_music_cnn(len(classes), base_filters=4)
    model.save(models_dir / MUSIC_FILES["model"])
    (models_dir / MUSIC_FILES["labels"]).write_text(
        json.dumps({"classes": classes, "display_names": ["Blues", "Jazz", "Rock"]}))
    (models_dir / MUSIC_FILES["metadata"]).write_text(json.dumps({
        "model_name": "TEST-ONLY random model", "sample_rate": af.SAMPLE_RATE, "window_seconds": af.WINDOW_SECONDS,
        "n_mels": af.N_MELS, "n_fft": af.N_FFT, "hop_length": af.HOP_LENGTH, "norm_mean": -40.0, "norm_std": 20.0}))
