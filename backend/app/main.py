"""GenreAI FastAPI application entry point.  Run:  uvicorn app.main:app --reload"""
import logging
import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")  # quieter TensorFlow logs

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.errors import AppError
from app.routes import health, music, video

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("genreai")


def _error(status: int, code: str, message: str, hint: str | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "hint": hint}})


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Genre classification for uploaded music (audio) and video. "
                    "Predictions come only from models trained locally; see /api/health for readiness.",
    )
    @app.middleware("http")
    async def reject_oversized_requests(request: Request, call_next):
        """Early rejection using Content-Length (the streaming check in utils/files.py is the backstop)."""
        length = request.headers.get("content-length")
        if request.method == "POST" and length and length.isdigit():
            if int(length) > settings.max_upload_bytes + 1024 * 1024:  # +1 MB for multipart overhead
                return _error(413, "file_too_large", f"File exceeds the {settings.max_upload_mb} MB upload limit.",
                              "Use a smaller file, or raise MAX_UPLOAD_MB in backend/.env.")
        return await call_next(request)

    # Added LAST so it is the outermost layer: even early 413 responses then carry CORS headers
    # (otherwise the browser would show a vague network error instead of our message).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError):
        return _error(exc.status_code, exc.code, exc.message, exc.hint)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, __: RequestValidationError):
        return _error(422, "invalid_request", "The request was invalid. Send the media as multipart form field 'file'.")

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception):
        logger.exception("Unhandled error: %s", type(exc).__name__)  # no file contents or paths are returned
        return _error(500, "internal_error", "Something went wrong while processing the request.")

    app.include_router(health.router)
    app.include_router(music.router)
    app.include_router(video.router)

    @app.get("/", include_in_schema=False)
    def root():
        return {"name": settings.app_name, "docs": "/docs", "health": "/api/health"}

    return app


app = create_app()
