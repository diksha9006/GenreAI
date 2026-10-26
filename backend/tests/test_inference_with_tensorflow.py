"""Needs TensorFlow. Uses a TEST-ONLY randomly initialised tiny model to verify the inference plumbing
(response structure, aggregation, label mapping). It says nothing about real genre accuracy."""
import pytest

tf = pytest.importorskip("tensorflow")
from tests.helpers import write_fake_music_artifacts  # noqa: E402

pytestmark = pytest.mark.requires_tensorflow


def test_music_prediction_response_structure(client, wav_bytes, isolated_dirs):
    pytest.importorskip("librosa")
    write_fake_music_artifacts(isolated_dirs / "models")

    health = client.get("/api/health").json()
    assert next(m for m in health["models"] if m["key"] == "music")["ready"] is True
    assert client.get("/api/music/genres").json()["genres"] == ["Blues", "Jazz", "Rock"]

    r = client.post("/api/music/predict", files={"file": ("tone.wav", wav_bytes, "audio/wav")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["media_type"] == "audio" and body["modality"] == "audio"
    assert body["filename"] == "tone.wav"
    assert body["predicted_genre"] in {"Blues", "Jazz", "Rock"}
    assert len(body["top_predictions"]) == 3 and len(body["probabilities"]) == 3
    assert sum(p["probability"] for p in body["probabilities"]) == pytest.approx(1.0, abs=1e-3)
    assert body["confidence"] == body["top_predictions"][0]["probability"]
    assert body["details"]["windows_analyzed"] >= 1
    assert body["processing_ms"] >= 0 and "not necessarily" in body["confidence_note"]


def test_too_short_audio_is_rejected_even_with_a_model(client, isolated_dirs):
    pytest.importorskip("librosa")
    from tests.helpers import make_wav_bytes, write_fake_music_artifacts
    write_fake_music_artifacts(isolated_dirs / "models")
    r = client.post("/api/music/predict", files={"file": ("short.wav", make_wav_bytes(1.0), "audio/wav")})
    assert r.status_code == 422 and "too short" in r.json()["error"]["message"].lower()
