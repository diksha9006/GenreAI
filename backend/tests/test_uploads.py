"""Upload validation. Runs WITHOUT trained weights (validation happens before any model is needed)."""
from app.config import get_settings


def post(client, kind, name, data, ctype="application/octet-stream"):
    return client.post(f"/api/{kind}/predict", files={"file": (name, data, ctype)})


def err(resp):
    return resp.json()["error"]


def test_unsupported_extension_rejected(client):
    r = post(client, "music", "notes.txt", b"hello", "text/plain")
    assert r.status_code == 415 and err(r)["code"] == "unsupported_file_type"


def test_video_sent_to_audio_endpoint_gives_helpful_hint(client):
    r = post(client, "music", "clip.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64)
    assert r.status_code == 415 and "video" in err(r)["hint"]


def test_wrong_content_type_rejected(client):
    r = post(client, "music", "a.wav", b"RIFF", "application/pdf")
    assert r.status_code == 415


def test_fake_wav_with_text_content_rejected(client):
    r = post(client, "music", "fake.wav", b"this is plain text, not audio" * 10, "audio/wav")
    assert r.status_code == 422 and err(r)["code"] == "invalid_media"


def test_empty_file_rejected(client):
    r = post(client, "music", "empty.wav", b"", "audio/wav")
    assert r.status_code == 400 and err(r)["code"] == "empty_file"


def test_oversized_file_rejected(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_mb", 1)
    data = b"RIFF\x00\x00\x00\x00WAVE" + b"\x00" * (2 * 1024 * 1024)
    r = post(client, "music", "big.wav", data, "audio/wav")
    assert r.status_code == 413 and err(r)["code"] == "file_too_large"


def test_missing_file_field_rejected(client):
    r = client.post("/api/music/predict")
    assert r.status_code == 422 and err(r)["code"] == "invalid_request"


def test_error_responses_do_not_leak_server_paths(client):
    r = post(client, "video", "x.mp4", b"\x00\x00\x00\x18ftypmp42" + b"garbage" * 50, "video/mp4")
    text = r.text.lower()
    assert "genreai_" not in text and "/tmp" not in text and "\\temp" not in text
