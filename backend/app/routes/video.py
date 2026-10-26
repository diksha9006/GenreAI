
from fastapi import APIRouter, File, UploadFile

from app.config import get_settings
from app.schemas import GenresResponse, MetricsResponse, PredictionResponse
from app.services import prediction_service as ps
from app.services.jobs import run_limited
from app.services.video_service import analyze_video
from app.routes._common import genres_response, metrics_response
from app.utils.files import stored_upload

router = APIRouter(prefix="/api/video", tags=["video"])


@router.get("/genres", response_model=GenresResponse)
def genres() -> GenresResponse:
    """Return the video categories supported by the CLIP classifier."""
    return GenresResponse(
        ready=True,
        genres=[
            "Cooking",
            "Dancing",
            "Sports",
            "Education",
            "Kids Cartoon",
            "Traveling",
        ],
        message=(
            "Video classification uses pretrained CLIP zero-shot inference. "
            "A custom video training dataset is not required."
        ),
    )


@router.get("/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    """Return evaluation metrics if a report exists."""
    return metrics_response(
        get_settings().reports_dir / "video_evaluation.json",
        "video",
        (
            "No video evaluation report is available yet. "
            "CLIP zero-shot classification is being used; "
            "custom-model training metrics are not generated automatically."
        ),
    )


@router.post("/predict", response_model=PredictionResponse)
async def predict(file: UploadFile = File(...)) -> PredictionResponse:
    """Classify an uploaded video using pretrained CLIP."""
    async with stored_upload(file, "video") as upload:
        return await run_limited(
    analyze_video,
    upload.path,
    upload.display_name,
)
        
