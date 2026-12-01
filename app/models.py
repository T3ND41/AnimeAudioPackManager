from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AudioStreamInfo:
    """One audio stream as reported by ffprobe (no guessing applied)."""
    stream_index: int
    codec: str
    channels: int | None
    sample_rate: int | None
    bit_rate: int | None
    language_code: str | None   # raw ffprobe tag, normalized later; None = unknown
    track_title: str | None
    is_default: bool
    is_commentary: bool
    # Only set when there was NO language tag but the track title contains a
    # recognizable hint. Never silently applied; surfaced for user confirmation.
    suggested_code: str | None = None


@dataclass
class VideoInspection:
    path: str
    duration: float | None
    container: str
    audio_streams: list[AudioStreamInfo] = field(default_factory=list)


@dataclass
class DownloadJob:
    episode_id: int | None
    language_code: str
    source: str                 # 'local_extract' | 'online'
    url_or_path: str
    status: str = "queued"
    progress: float = 0.0
    error: str | None = None
    id: int | None = None