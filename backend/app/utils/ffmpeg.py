"""Thin, safe wrappers around the FFmpeg command line (no shell, argument lists only)."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from app.config import get_settings
from app.errors import FfmpegUnavailableError, InvalidMediaError, ProcessingLimitError

INSTALL_HINT = (
    "Install FFmpeg (Windows PowerShell: `winget install Gyan.FFmpeg`), reopen the terminal, "
    "or set FFMPEG_PATH in backend/.env to the full path of ffmpeg.exe."
)


def ffmpeg_available() -> bool:
    path = get_settings().ffmpeg_path
    return shutil.which(path) is not None or Path(path).is_file()


def _run(args: list[str], timeout: int | None = None) -> subprocess.CompletedProcess:
    settings = get_settings()
    cmd = [settings.ffmpeg_path, "-hide_banner", "-nostdin", *args]
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout or settings.ffmpeg_timeout_seconds,
            check=False,
        )
    except FileNotFoundError as exc:
        raise FfmpegUnavailableError("FFmpeg is not installed or not on PATH.", hint=INSTALL_HINT) from exc
    except subprocess.TimeoutExpired as exc:
        raise ProcessingLimitError(
            "Media conversion took too long and was stopped.",
            hint="Try a shorter or smaller file.",
        ) from exc


def convert_audio_to_wav(src: Path, dst: Path, max_seconds: int) -> None:
    """Decode any FFmpeg-readable audio into 22.05 kHz mono WAV (capped in length)."""
    result = _run(
        ["-loglevel", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "22050",
         "-t", str(max_seconds), str(dst)]
    )
    if result.returncode != 0 or not dst.exists() or dst.stat().st_size == 0:
        raise InvalidMediaError(
            "The audio file could not be decoded. It may be corrupt or use an unsupported codec."
        )


def transcode_video_to_mp4(src: Path, dst: Path, max_seconds: int) -> None:
    """Re-encode a video (video stream only, downscaled, length-capped) so OpenCV can read it."""
    result = _run(
        ["-loglevel", "error", "-y", "-i", str(src), "-an", "-t", str(max_seconds),
         "-vf", "scale=-2:480", str(dst)]
    )
    if result.returncode != 0 or not dst.exists() or dst.stat().st_size == 0:
        raise InvalidMediaError(
            "The video file could not be decoded. It may be corrupt or use an unsupported codec."
        )


def has_audio_stream(src: Path) -> bool | None:
    """True/False if FFmpeg reports an audio stream, None if FFmpeg is unavailable."""
    if not ffmpeg_available():
        return None
    try:
        result = _run(["-i", str(src)], timeout=30)  # exits non-zero (no output file) - that's expected
    except (FfmpegUnavailableError, ProcessingLimitError):
        return None
    return bool(re.search(r"Stream #\d+:\d+.*: Audio:", result.stderr))
