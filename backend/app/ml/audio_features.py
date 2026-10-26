"""Audio preprocessing shared by TRAINING and INFERENCE (so both use identical features).

Pipeline:  waveform (22.05 kHz mono)  ->  3-second windows  ->  log-mel spectrogram per window.
Each window becomes one CNN input of shape (N_MELS, frames, 1).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from app.errors import InvalidMediaError

SAMPLE_RATE = 22050
WINDOW_SECONDS = 3.0
N_MELS = 128
N_FFT = 2048
HOP_LENGTH = 512
WINDOW_SAMPLES = int(SAMPLE_RATE * WINDOW_SECONDS)
# librosa pads the signal (center=True): frames = 1 + samples // hop
N_FRAMES = 1 + WINDOW_SAMPLES // HOP_LENGTH
INPUT_SHAPE = (N_MELS, N_FRAMES, 1)
SILENCE_RMS_THRESHOLD = 1e-4


def window_waveform(y: np.ndarray, hop_seconds: float) -> np.ndarray:
    """Cut a waveform into fixed-length windows. Returns shape (n_windows, WINDOW_SAMPLES).

    Raises InvalidMediaError if the audio is shorter than one window.
    """
    if y.ndim != 1:
        raise ValueError("expected a mono waveform")
    if len(y) < WINDOW_SAMPLES:
        raise InvalidMediaError(
            f"Audio is too short: at least {WINDOW_SECONDS:.0f} seconds are required.",
        )
    hop = max(1, int(SAMPLE_RATE * hop_seconds))
    starts = range(0, len(y) - WINDOW_SAMPLES + 1, hop)
    return np.stack([y[s : s + WINDOW_SAMPLES] for s in starts]).astype(np.float32)


def ensure_not_silent(y: np.ndarray) -> None:
    rms = float(np.sqrt(np.mean(np.square(y, dtype=np.float64)))) if len(y) else 0.0
    if rms < SILENCE_RMS_THRESHOLD:
        raise InvalidMediaError("The audio appears to be silent, so no genre can be predicted.")


def windows_to_features(windows: np.ndarray) -> np.ndarray:
    """Log-mel spectrograms for each window -> float32 array (n, N_MELS, N_FRAMES, 1)."""
    import librosa  # imported lazily: slow to import, not needed by the health endpoint

    out = np.empty((len(windows), *INPUT_SHAPE), dtype=np.float32)
    for i, w in enumerate(windows):
        mel = librosa.feature.melspectrogram(
            y=w, sr=SAMPLE_RATE, n_fft=N_FFT, hop_length=HOP_LENGTH, n_mels=N_MELS
        )
        db = librosa.power_to_db(mel, ref=np.max)  # per-window loudness normalisation
        out[i, :, :, 0] = db[:, :N_FRAMES]
    return out


def load_waveform(path: Path, offset: float = 0.0, duration: float | None = None) -> np.ndarray:
    """Decode audio to mono float32 at SAMPLE_RATE."""
    import librosa

    try:
        y, _ = librosa.load(str(path), sr=SAMPLE_RATE, mono=True, offset=offset, duration=duration)
    except Exception as exc:  # decoder errors vary widely (soundfile, audioread, ...)
        raise InvalidMediaError("The audio file could not be decoded.") from exc
    return y.astype(np.float32)


def normalize(features: np.ndarray, mean: float, std: float) -> np.ndarray:
    return ((features - mean) / (std + 1e-8)).astype(np.float32)
