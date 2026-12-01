"""Low-level FFmpeg invocation helpers (extraction + remux, shared)."""
from __future__ import annotations

import subprocess


class FFmpegError(RuntimeError):
    pass


def run_ffmpeg(ffmpeg_bin: str, args: list[str], timeout: int = 7200) -> None:
    try:
        proc = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-nostdin", "-y", *args],
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        raise FFmpegError(
            f"FFmpeg not found at '{ffmpeg_bin}'. Install it (https://ffmpeg.org/download.html) "
            "or set the path in Settings."
        ) from None
    except subprocess.TimeoutExpired:
        raise FFmpegError("FFmpeg timed out. The job was stopped; no output was completed.") from None
    if proc.returncode != 0:
        raise FFmpegError(f"FFmpeg failed: {proc.stderr.strip()[-800:]}")