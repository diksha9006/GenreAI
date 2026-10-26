"""Runs ONLY when real trained weights exist in backend/models (after running the training scripts)."""
import pytest

from app.services import prediction_service as ps

pytestmark = pytest.mark.requires_trained_model


def test_real_music_model_predicts(client):
    from pathlib import Path
    real_dir = Path(__file__).resolve().parents[1] / "models"
    needed = [real_dir / f for f in ps.MUSIC_FILES.values()]
    if not all(p.is_file() for p in needed):
        pytest.skip("No trained music model in backend/models - train it first.")
    pytest.importorskip("tensorflow"); pytest.importorskip("librosa")
    from app.config import get_settings
    from tests.helpers import make_wav_bytes
    get_settings().models_dir = real_dir
    r = client.post("/api/music/predict", files={"file": ("tone.wav", make_wav_bytes(6.0), "audio/wav")})
    assert r.status_code == 200
    body = r.json()
    assert body["predicted_genre"] in client.get("/api/music/genres").json()["genres"]
