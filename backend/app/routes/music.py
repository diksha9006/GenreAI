from fastapi import APIRouter, File, UploadFile

from app.config import get_settings
from app.schemas import GenresResponse, MetricsResponse, PredictionResponse
from app.services import prediction_service as ps
from app.services.audio_service import analyze_audio
from app.services.jobs import run_limited
from app.routes._common import genres_response, metrics_response
from app.utils.files import stored_upload

router = APIRouter(prefix="/api/music", tags=["music"])


@router.get("/genres", response_model=GenresResponse)
def genres() -> GenresResponse:
    """Genres supported by the TRAINED model (empty until a model has been trained)."""
    return genres_response(ps.music_status())


@router.get("/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    return metrics_response(
        get_settings().reports_dir / "music_evaluation.json", "music",
        "Run: python -m scripts.evaluate_music_model --dataset-dir ..\\datasets\\gtzan")


@router.post("/predict", response_model=PredictionResponse)
async def predict(file: UploadFile = File(...)) -> PredictionResponse:
    """Classify an uploaded audio file (WAV, MP3 or FLAC)."""
    async with stored_upload(file, "audio") as upload:
        return await run_limited(analyze_audio, upload.path, upload.display_name)
