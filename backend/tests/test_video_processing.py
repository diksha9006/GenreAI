import numpy as np
import pytest

pytest.importorskip("cv2")
from app.errors import InvalidMediaError  # noqa: E402
from app.ml import video_features as vf  # noqa: E402
from tests.helpers import make_avi_bytes  # noqa: E402


def test_probe_and_sample_frames(tmp_path):
    p = tmp_path / "v.avi"
    p.write_bytes(make_avi_bytes(tmp_path, frames=30))
    info = vf.probe_video(p)
    assert info.frame_count == 30 and info.width == 64 and info.height == 48
    frames = vf.sample_frames(p, num_frames=8)
    assert frames.shape == (8, vf.FRAME_SIZE, vf.FRAME_SIZE, 3) and frames.dtype == np.uint8


def test_fewer_frames_than_requested(tmp_path):
    p = tmp_path / "short.avi"
    p.write_bytes(make_avi_bytes(tmp_path, frames=3))
    assert vf.sample_frames(p, num_frames=16).shape[0] <= 3


def test_garbage_video_raises_clear_error(tmp_path):
    p = tmp_path / "bad.mp4"
    p.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"not really a video" * 100)
    with pytest.raises(InvalidMediaError):
        vf.sample_frames(p, num_frames=8)


def test_preprocess_range():
    out = vf.preprocess_for_mobilenet(np.array([[[[0, 127, 255]]]], dtype=np.uint8))
    assert out.min() >= -1.0 and out.max() <= 1.0
