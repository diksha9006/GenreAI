"""Application-specific exceptions. Each maps to an HTTP status and a stable error code."""
from __future__ import annotations


class AppError(Exception):
    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, hint: str | None = None):
        super().__init__(message)
        self.message = message
        self.hint = hint


class EmptyFileError(AppError):
    status_code, code = 400, "empty_file"


class FileTooLargeError(AppError):
    status_code, code = 413, "file_too_large"


class UnsupportedFileTypeError(AppError):
    status_code, code = 415, "unsupported_file_type"


class InvalidMediaError(AppError):
    """The file looks like the right type but cannot be decoded, or its content does not match."""
    status_code, code = 422, "invalid_media"


class ProcessingLimitError(AppError):
    status_code, code = 422, "processing_limit_exceeded"


class ModelNotReadyError(AppError):
    status_code, code = 503, "model_not_ready"


class ModelLoadError(AppError):
    status_code, code = 500, "model_load_failed"


class FfmpegUnavailableError(AppError):
    status_code, code = 503, "ffmpeg_unavailable"
