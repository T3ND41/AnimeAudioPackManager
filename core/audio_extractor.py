"""Stream-copy-first audio extraction.

Rules implemented here:
- Choose a container the source codec supports WITHOUT re-encoding. MKA is a
  universal audio container: any known codec may be stream-copied into it.
- If no lossless target is possible, require explicit user approval
  (allow_transcode=True) and use a configured target codec.
- Write to a temp name, validate, then rename -> never leaves a half file
  that looks complete.
- Never touches the source video.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from core.ffmpeg_engine import FFmpegError, run_ffmpeg
from core.ffprobe_engine import FFprobeError, has_video_stream, inspect_video

# codec -> its native extension (preferred when no specific one is requested)
LOSSLESS_TARGETS: dict[str, str] = {
    "aac": "m4a",
    "mp3": "mp3",
    "flac": "flac",
    "opus": "opus",
    "vorbis": "opus",       # Ogg Vorbis lives in Ogg container
    "ac3": "ac3",
    "eac3": "eac3",
    "dts": "mka",
    "truehd": "mka",
    "pcm_s16le": "mka",
    "pcm_s24le": "mka",
}
# MKA holds any audio codec losslessly; MKV likewise.
UNIVERSAL_CONTAINERS = {"mka", "mkv"}
FALLBACK_EXTENSION = "mka"

TRANSCODE_DEFAULTS: dict[str, str] = {"mp3": "192k", "aac": "192k", "opus": "160k"}


class ExtractionNotPossible(RuntimeError):
    """Raised when the stream cannot be copied and transcoding was not approved."""


def choose_extension(codec: str) -> str:
    return LOSSLESS_TARGETS.get(codec, FALLBACK_EXTENSION)


def can_stream_copy(codec: str, target_ext: str) -> bool:
    """True when the codec can be copied into the target container as-is.
    Native container always works; MKA/MKV accept any known audio codec."""
    native = LOSSLESS_TARGETS.get(codec)
    if native is None:
        return False
    return target_ext == native or target_ext in UNIVERSAL_CONTAINERS


def _sanitize(text: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", text).strip().rstrip(".")


def output_path(audio_root: Path, series: str, season: int, episode: int,
                lang: str, ext: str, template: str) -> Path:
    name = template.format(episode=episode, lang2=lang, ext=ext)
    return audio_root / _sanitize(series) / f"Season {season:02d}" / "Audio" / _sanitize(lang) / name


def extract_audio(video_path: str | Path, stream_index: int, dest: Path,
                  ffprobe_bin: str = "ffprobe", ffmpeg_bin: str = "ffmpeg",
                  language_tag: str | None = None,
                  allow_transcode: bool = False,
                  transcode_codec: str | None = None) -> tuple[Path, str]:
    """Extract one audio stream. Returns (final_path, mode) where mode is
    'copy' or 'transcode'. Raises on any failure; never leaves partial files."""
    video_path = str(video_path)
    if not Path(video_path).exists():
        raise FFprobeError(f"Source video not found: {video_path}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise FFmpegError(
            f"Output already exists: {dest}. The app refuses to overwrite; "
            "remove it or enable duplicate skipping."
        )

    info = inspect_video(video_path, ffprobe_bin)
    stream = next((s for s in info.audio_streams if s.stream_index == stream_index), None)
    if stream is None:
        raise FFprobeError(f"No audio stream with index {stream_index} in '{video_path}'.")

    tmp = dest.with_suffix(dest.suffix + ".part")

    args = ["-i", video_path, "-map", f"0:{stream_index}", "-vn"]
    mode = "copy"
    target_ext = dest.suffix.lstrip(".").lower()
    if can_stream_copy(stream.codec, target_ext):
        args += ["-c:a", "copy"]
    else:
        if not allow_transcode:
            raise ExtractionNotPossible(
                f"Codec '{stream.codec}' cannot be stream-copied into '.{target_ext}'. "
                "Re-encoding would change audio quality, so it needs your approval. "
                "Enable transcoding or choose a compatible output format (MKA is universal)."
            )
        mode = "transcode"
        args += ["-c:a", transcode_codec or "libmp3lame"]
        key = "mp3" if (transcode_codec or "libmp3lame") == "libmp3lame" else (transcode_codec or "")
        if key in TRANSCODE_DEFAULTS:
            args += ["-b:a", TRANSCODE_DEFAULTS[key]]

    if language_tag:
        args += ["-metadata:s:a:0", f"language={language_tag}"]
    if stream.track_title:
        args += ["-metadata:s:a:0", f"title={stream.track_title}"]
    args += [str(tmp)]

    try:
        run_ffmpeg(ffmpeg_bin, args)
        # Validate: output must exist, be non-empty, contain audio, and NO video.
        check = inspect_video(tmp, ffprobe_bin)
        has_audio = len(check.audio_streams) >= 1
        bad_video = has_video_stream(tmp, ffprobe_bin)
        if not has_audio or bad_video or tmp.stat().st_size == 0:
            raise FFmpegError(
                "Extracted file failed validation (empty, silent, or contains video). "
                "It was discarded; the original is untouched."
            )
        os.replace(tmp, dest)
        return dest, mode
    except Exception:
        tmp.unlink(missing_ok=True)   # never leave partial files that look complete
        raise