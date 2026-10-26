"""Shared fixtures. All media is synthetic and generated on the fly - no dataset is needed."""
import io
import json
from pathlib import Path

import numpy as np
import pytest

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from tests.helpers import make_avi_bytes, make_wav_bytes


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    """Point models/reports at EMPTY temp folders so tests never depend on real trained weights."""
    s = get_settings()
    monkeypatch.setattr(s, "models_dir", tmp_path / "models")
    monkeypatch.setattr(s, "reports_dir", tmp_path / "reports")
    (tmp_path / "models").mkdir()
    (tmp_path / "reports").mkdir()
    from app.services import prediction_service
    prediction_service._cache.clear()
    return tmp_path


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def wav_bytes():
    return make_wav_bytes()


@pytest.fixture
def avi_bytes(tmp_path):
    return make_avi_bytes(tmp_path)
