import json
from pathlib import Path

from app.schemas import GenresResponse, MetricsResponse, ModelStatus


def genres_response(status: ModelStatus) -> GenresResponse:
    return GenresResponse(ready=status.ready, genres=status.genres,
                          message=None if status.ready else status.message)


def metrics_response(path: Path, what: str, how: str) -> MetricsResponse:
    """Return a real evaluation report if it exists - otherwise say clearly that none exists."""
    if not path.is_file():
        return MetricsResponse(available=False,
                               message=f"No {what} evaluation report exists yet. {how}")
    try:
        return MetricsResponse(available=True, report=json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return MetricsResponse(available=False,
                               message=f"The {what} evaluation report is unreadable. Re-run the evaluation.")
