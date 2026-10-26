"""Pydantic response models (the API contract)."""
from typing import Any, Literal, Optional

from pydantic import BaseModel


class ClassScore(BaseModel):
    genre: str
    probability: float


class PredictionResponse(BaseModel):
    filename: str
    media_type: Literal["audio", "video"]
    # Which data the model actually looked at.
    modality: Literal["audio", "video_frames"]
    predicted_genre: str
    confidence: float
    top_predictions: list[ClassScore]
    probabilities: list[ClassScore]
    model_name: str
    processing_ms: int
    details: dict[str, Any]
    confidence_note: str


ModelState = Literal["ready", "not_trained", "tensorflow_missing", "invalid_artifacts"]


class ModelStatus(BaseModel):
    key: Literal["music", "video"]
    name: str
    media_type: Literal["audio", "video"]
    ready: bool
    status: ModelState
    message: str
    genres: list[str]
    missing_artifacts: list[str]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    ffmpeg_available: bool
    tensorflow_available: bool
    max_upload_mb: int
    models: list[ModelStatus]


class GenresResponse(BaseModel):
    ready: bool
    genres: list[str]
    message: Optional[str] = None


class MetricsResponse(BaseModel):
    available: bool
    message: Optional[str] = None
    report: Optional[dict[str, Any]] = None


class ErrorBody(BaseModel):
    code: str
    message: str
    hint: Optional[str] = None


class ErrorResponse(BaseModel):
    error: ErrorBody
