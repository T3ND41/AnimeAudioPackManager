"""FFprobe wrapper. Only reports what the file actually contains."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from app.models import AudioStreamInfo, VideoInspection


class FFprobeError(RuntimeError):
    pass


def _run(ffprobe: str, args: list[str]) -> str:
    try:
        proc = subprocess.run(
            [ffprobe, *args],
            capture_output=True, text=True, timeout=120,
            encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        raise FFprobeError(
            f"FFprobe not found at '{ffprobe}'. "
            "Install FFmpeg (https://ffmpeg.org/download.html) or set the path in Settings."
        ) from None
    except subprocess.TimeoutExpired:
        raise FFprobeError("FFprobe timed out while reading the file.") from None
    if proc.returncode != 0:
        raise FFprobeError(f"FFprobe failed: {proc.stderr.strip()[:500]}")
    return proc.stdout


def inspect_video(path: str | Path, ffprobe_bin: str = "ffprobe") -> VideoInspection:
    """Inspect a single video file. Raises FFprobeError on unreadable/corrupt files."""
    p = str(path)
    out = _run(ffprobe_bin, [
        "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", "-i", p,
    ])
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        raise FFprobeError(f"Could not parse FFprobe output for '{p}'.") from None

    streams: list[AudioStreamInfo] = []
    for s in data.get("streams", []):
        if s.get("codec_type") != "audio":
            continue
        disposition = s.get("disposition", {}) or {}
        tags = s.get("tags", {}) or {}
        title = tags.get("title")
        streams.append(AudioStreamInfo(
            stream_index=int(s["index"]),
            codec=s.get("codec_name", "unknown"),
            channels=int(s["channels"]) if s.get("channels") else None,
            sample_rate=int(s["sample_rate"]) if s.get("sample_rate") else None,
            bit_rate=int(s["bit_rate"]) if s.get("bit_rate") else None,
            language_code=tags.get("language") or None,
            track_title=title,
            is_default=bool(disposition.get("default")),
            is_commentary=bool(disposition.get("comment")) or _title_mentions_commentary(title),
        ))
    fmt = data.get("format", {})
    return VideoInspection(
        path=p,
        duration=float(fmt["duration"]) if fmt.get("duration") else None,
        container=(fmt.get("format_name") or "unknown").split(",")[0],
        audio_streams=streams,
    )


def has_video_stream(path: str | Path, ffprobe_bin: str = "ffprobe") -> bool:
    """True if the file contains a real video stream (not cover art)."""
    p = str(path)
    out = _run(ffprobe_bin, [
        "-v", "error", "-print_format", "json", "-show_streams", "-i", p,
    ])
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return True   # unreadable output -> treat as invalid
    for s in data.get("streams", []):
        if s.get("codec_type") == "video" and s.get("codec_name") not in ("mjpeg", "png", "bmp"):
            return True
    return False


def _title_mentions_commentary(title: str | None) -> bool:
    if not title:
        return False
    t = title.lower()
    return "commentary" in t or "descriptive" in t or "director" in t