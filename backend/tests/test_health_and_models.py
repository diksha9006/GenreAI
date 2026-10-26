"""Runs WITHOUT trained weights."""

def test_health_endpoint_reports_real_model_state(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert {m["key"] for m in body["models"]} == {"music", "video"}
    for m in body["models"]:
        assert m["ready"] is False  # empty models dir in tests
        assert m["status"] == "not_trained"
        assert m["missing_artifacts"]
        assert m["genres"] == []
        assert "train" in m["message"].lower()


def test_genres_empty_until_trained(client):
    for kind in ("music", "video"):
        body = client.get(f"/api/{kind}/genres").json()
        assert body["ready"] is False and body["genres"] == [] and body["message"]


def test_metrics_unavailable_without_report(client):
    for kind in ("music", "video"):
        body = client.get(f"/api/{kind}/metrics").json()
        assert body["available"] is False and body["report"] is None and body["message"]


def test_metrics_returns_real_report_when_present(client, isolated_dirs):
    import json
    (isolated_dirs / "reports" / "music_evaluation.json").write_text(json.dumps({"model_name": "x", "primary_level": {}}))
    body = client.get("/api/music/metrics").json()
    assert body["available"] is True and body["report"]["model_name"] == "x"
