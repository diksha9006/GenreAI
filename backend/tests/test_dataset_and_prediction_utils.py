import numpy as np
import pytest

from app.ml import dataset as ds


def _make_dataset(root, classes, n=12, ext=".wav"):
    for c in classes:
        (root / c).mkdir(parents=True)
        for i in range(n):
            (root / c / f"{c}.{i:05d}{ext}").write_bytes(b"x")


def test_discovery_and_leak_free_split(tmp_path):
    _make_dataset(tmp_path, ["blues", "jazz", "rock"], n=20)
    info = ds.discover_dataset(tmp_path, ds.TRAIN_AUDIO_EXTENSIONS, "audio")
    assert info.classes == ["blues", "jazz", "rock"] and len(info.items) == 60
    assert any("missing classes" in w for w in info.warnings)  # not a full GTZAN layout
    train, val, test = ds.split_items(info.items, 0.15, 0.15, seed=1)
    sets = [{p for p, _ in s} for s in (train, val, test)]
    assert sum(len(s) for s in sets) == 60
    assert not (sets[0] & sets[1]) and not (sets[0] & sets[2]) and not (sets[1] & sets[2])  # no track overlap
    assert {y for _, y in test} == {0, 1, 2}  # stratified


def test_finds_gtzan_subfolder(tmp_path):
    _make_dataset(tmp_path / "Data" / "genres_original", ["blues", "hiphop"], n=10)
    info = ds.discover_dataset(tmp_path, ds.TRAIN_AUDIO_EXTENSIONS, "audio")
    assert info.classes == ["blues", "hiphop"]
    assert ds.display_name("hiphop") == "Hip-hop"


def test_missing_or_tiny_dataset_gives_actionable_errors(tmp_path):
    with pytest.raises(ds.DatasetError, match="not found"):
        ds.discover_dataset(tmp_path / "nope", ds.TRAIN_AUDIO_EXTENSIONS, "audio")
    _make_dataset(tmp_path, ["a", "b"], n=3)
    with pytest.raises(ds.DatasetError, match="at least"):
        ds.discover_dataset(tmp_path, ds.TRAIN_AUDIO_EXTENSIONS, "audio")


def test_summarize_ranks_and_returns_top_three():
    pytest.importorskip("fastapi")
    from app.services.prediction_service import summarize
    genre, conf, top3, ranked = summarize(np.array([0.1, 0.6, 0.05, 0.25]), ["A", "B", "C", "D"])
    assert genre == "B" and conf == pytest.approx(0.6)
    assert [s.genre for s in top3] == ["B", "D", "A"] and len(ranked) == 4
    assert sum(s.probability for s in ranked) == pytest.approx(1.0, abs=1e-5)


def test_evaluation_metrics_match_hand_computation():
    from app.ml.evaluation import classification_metrics
    m = classification_metrics([0, 0, 1, 1], [0, 1, 1, 1], ["a", "b"])
    assert m["accuracy"] == pytest.approx(0.75)
    assert m["confusion_matrix"] == [[1, 1], [0, 2]]
    assert m["per_class"]["b"]["precision"] == pytest.approx(2 / 3)
    assert m["per_class"]["a"]["recall"] == pytest.approx(0.5)
