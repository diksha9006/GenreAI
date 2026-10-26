"""Application settings (read from environment variables or backend/.env)."""
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "GenreAI API"
    app_version: str = "1.0.0"

    # Uploads
    max_upload_mb: int = 100
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Artifact locations
    models_dir: Path = BACKEND_DIR / "models"
    reports_dir: Path = BACKEND_DIR / "reports"

    # FFmpeg
    ffmpeg_path: str = "ffmpeg"
    ffmpeg_timeout_seconds: int = 120

    # Audio limits
    audio_analysis_seconds: int = 30
    max_audio_seconds: int = 1800
    audio_inference_hop_seconds: float = 1.5

    # Video limits
    max_video_seconds: int = 600
    video_num_frames: int = 16

    # Concurrency
    max_concurrent_analyses: int = 2

    @field_validator("models_dir", "reports_dir")
    @classmethod
    def _resolve_relative(cls, value: Path) -> Path:
        return value if value.is_absolute() else BACKEND_DIR / value

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_mb * 1024 * 1024)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
