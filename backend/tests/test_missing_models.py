"""Valid media + no trained model -> honest 503 (never a made-up prediction)."""

def test_music_predict_without_model_returns_actionable_503(client, wav_bytes):
    r = client.post("/api/music/predict", files={"file": ("tone.wav", wav_bytes, "audio/wav")})
    assert r.status_code == 503
    e = r.json()["error"]
    assert e["code"] == "model_not_ready"
    assert "train_music_model" in e["hint"]
    assert "predicted_genre" not in r.json()


def test_video_predict_without_model_returns_actionable_503(client, avi_bytes):
    r = client.post("/api/video/predict", files={"file": ("clip.avi", avi_bytes, "video/x-msvideo")})
    assert r.status_code == 503
    e = r.json()["error"]
    assert e["code"] == "model_not_ready"
    assert "train_video_model" in e["hint"]
    assert "predicted_genre" not in r.json()
