import numpy as np
import pytest

pytest.importorskip("librosa")
from app.errors import InvalidMediaError  # noqa: E402
from app.ml import audio_features as af  # noqa: E402


def _tone(seconds, sr=af.SAMPLE_RATE):
    t = np.arange(int(seconds * sr)) / sr
    return (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def test_windowing_counts_and_shape():
    windows = af.window_waveform(_tone(10.0), hop_seconds=1.5)
    assert windows.shape == (5, af.WINDOW_SAMPLES)  # starts at 0, 1.5, 3, 4.5, 6 (+3s <= 10s)


def test_exactly_one_window_for_three_seconds():
    assert af.window_waveform(_tone(3.0), hop_seconds=1.5).shape[0] == 1


def test_too_short_audio_rejected():
    with pytest.raises(InvalidMediaError):
        af.window_waveform(_tone(2.0), hop_seconds=1.5)


def test_features_have_fixed_shape_and_are_finite():
    feats = af.windows_to_features(af.window_waveform(_tone(6.0), hop_seconds=3.0))
    assert feats.shape == (2, *af.INPUT_SHAPE)
    assert feats.dtype == np.float32 and np.isfinite(feats).all()


def test_silence_rejected():
    with pytest.raises(InvalidMediaError):
        af.ensure_not_silent(np.zeros(af.WINDOW_SAMPLES, dtype=np.float32))


def test_normalize_uses_given_statistics():
    x = np.full((1, *af.INPUT_SHAPE), 10.0, dtype=np.float32)
    assert np.allclose(af.normalize(x, mean=10.0, std=2.0), 0.0)
