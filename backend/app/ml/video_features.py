"""Video frame extraction with OpenCV (shared by training and inference)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.errors import InvalidMediaError

FRAME_SIZE = 224  # MobileNetV2 input size


@dataclass
class VideoInfo:
    fps: float
    frame_count: int
    width: int
    height: int
    duration_seconds: float


def probe_video(path: Path) -> VideoInfo:
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise InvalidMediaError("The video file could not be opened. It may be corrupt or use an unsupported codec.")
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    finally:
        cap.release()  # required on Windows, otherwise the temp file cannot be deleted
    if frame_count <= 0 or width <= 0 or height <= 0:
        raise InvalidMediaError("The video contains no readable frames.")
    duration = frame_count / fps if fps > 0 else 0.0
    return VideoInfo(fps, frame_count, width, height, duration)


def sample_frames(path: Path, num_frames: int, size: int = FRAME_SIZE) -> np.ndarray:
    """Evenly spaced RGB frames resized to (size, size). Returns uint8 (n, size, size, 3)."""
    info = probe_video(path)
    n = max(1, min(num_frames, info.frame_count))
    indices = np.unique(((np.arange(n) + 0.5) / n * info.frame_count).astype(int))

    frames: list[np.ndarray] = []
    cap = cv2.VideoCapture(str(path))
    try:
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ok, bgr = cap.read()
            if not ok or bgr is None:
                continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            frames.append(cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA))
    finally:
        cap.release()

    if len(frames) < max(1, len(indices) // 2):
        raise InvalidMediaError("Too few frames could be decoded from this video.")
    return np.stack(frames).astype(np.uint8)


def preprocess_for_mobilenet(frames: np.ndarray) -> np.ndarray:
    """Scale uint8 RGB to [-1, 1] (same as keras.applications.mobilenet_v2.preprocess_input)."""
    return frames.astype(np.float32) / 127.5 - 1.0
