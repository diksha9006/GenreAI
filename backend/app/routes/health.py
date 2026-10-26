from fastapi import APIRouter

from app.config import get_settings
from app.schemas import HealthResponse
from app.services import prediction_service as ps
from app.utils.ffmpeg import ffmpeg_available

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Backend liveness plus real readiness of each model (based on artifacts on disk)."""
    s = get_settings()
    return HealthResponse(
        status="ok",
        version=s.app_version,
        ffmpeg_available=ffmpeg_available(),
        tensorflow_available=ps.tensorflow_available(),
        max_upload_mb=s.max_upload_mb,
        models=[ps.music_status(), ps.video_status()],
    )
