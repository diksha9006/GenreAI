"""Helpers shared by train_music_model.py and evaluate_music_model.py."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from app.ml import audio_features as af


def extract_split_features(items, hop_seconds: float, log_every: int = 100):
    """Load each track, cut it into windows, compute log-mel features.

    Returns (X, y_window, track_index_per_window, usable_items).
    Tracks that cannot be decoded or are too short are skipped and reported.
    """
    xs, ys, tids, usable = [], [], [], []
    skipped = []
    for n, (path, label) in enumerate(items, 1):
        try:
            y = af.load_waveform(path, duration=30.0)
            af.ensure_not_silent(y)
            feats = af.windows_to_features(af.window_waveform(y, hop_seconds))
        except Exception as exc:  # noqa: BLE001 - report and continue; e.g. GTZAN's known-corrupt jazz.00054
            skipped.append((path.name, str(exc)))
            continue
        tid = len(usable)
        usable.append((path, label))
        xs.append(feats)
        ys.extend([label] * len(feats))
        tids.extend([tid] * len(feats))
        if n % log_every == 0:
            print(f"    processed {n}/{len(items)} tracks")
    for name, why in skipped:
        print(f"    SKIPPED {name}: {why}")
    if not xs:
        raise RuntimeError("No usable audio could be processed.")
    return np.concatenate(xs), np.asarray(ys), np.asarray(tids), usable


def predict_in_batches(model, x: np.ndarray, batch_size: int = 64) -> np.ndarray:
    out = [np.asarray(model(x[i : i + batch_size], training=False)) for i in range(0, len(x), batch_size)]
    return np.concatenate(out)


def aggregate_by_track(window_probs: np.ndarray, track_ids: np.ndarray, n_tracks: int) -> np.ndarray:
    """Average window probabilities per track (the same aggregation used by the API)."""
    return np.stack([window_probs[track_ids == t].mean(axis=0) for t in range(n_tracks)])
