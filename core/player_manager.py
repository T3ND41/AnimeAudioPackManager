"""External player integration and MKV remuxing.

- Opens episode video / matching audio file in the user's configured player.
- Remux combines the original video and downloaded audio into a NEW MKV
  (never touches the original), preserving existing audio + subtitle tracks,
  adding language metadata and optional default-language flag.

Compatibility note surfaced to users: not every player auto-loads external
audio files; VLC/MPV do with matching names or manual track selection.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from core.ffmpeg_engine import FFmpegError, run_ffmpeg


class PlayerManager:
    def __init__(self, player_path: str = "") -> None:
        self.player_path = player_path

    def open_in_player(self, file_path: str) -> None:
        if not self.player_path:
            # Fall back to the OS default handler; VLC/MPV is recommended.
            try:
                subprocess.run(["cmd", "/c", "start", "", str(file_path)], check=True,
                               timeout=30)
            except Exception:
                raise FFmpegError(
                    "No media player configured and the OS default failed. "
                    "Set your player (e.g. VLC) path in Settings."
                ) from None
            return
        try:
            subprocess.Popen([self.player_path, str(file_path)])
        except FileNotFoundError:
            raise FFmpegError(
                f"Configured player not found at '{self.player_path}'. "
                "Update the path in Settings."
            ) from None

    @staticmethod
    def play_with_external_audio(player_path: str, video: str, audio: str) -> None:
        """VLC/MPV syntax for loading an external audio track alongside a video."""
        if not player_path:
            raise FFmpegError(
                "Playing video with a separate audio file needs VLC or MPV. "
                "Configure the player path in Settings first."
            )
        subprocess.Popen([player_path, "--audio-track-file", audio, video])


def remux_with_audio(video_path: str | Path, audio_path: str | Path, dest: Path,
                     language_code: str, default_audio: bool,
                     ffmpeg_bin: str = "ffmpeg") -> Path:
    """Combine original video (all its streams) with a downloaded audio file
    into a NEW MKV. Stream-copy only; never re-encodes, never overwrites."""
    video_path, audio_path = str(video_path), str(audio_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise FFmpegError(
            f"Remux output already exists: {dest}. The app refuses to overwrite."
        )
    tmp = dest.with_suffix(dest.suffix + ".part")
    args = [
        "-i", video_path,
        "-i", audio_path,
        "-map", "0",          # all original streams (video, audio, subtitles)
        "-map", "1:0",        # the downloaded audio
        "-c", "copy",
        "-metadata:s:a:%d", "",   # placeholder replaced below
    ]
    # Count original audio streams so metadata targets the NEW track correctly.
    from core.ffprobe_engine import inspect_video
    orig = inspect_video(video_path)
    audio_idx = len(orig.audio_streams)          # new track index within output
    args = [
        "-i", video_path,
        "-i", audio_path,
        "-map", "0", "-map", "1:0",
        "-c", "copy",
        f"-metadata:s:a:{audio_idx}", f"language={language_code}",
    ]
    if default_audio:
        args.append(f"-disposition:a:{audio_idx}")
        args.append("default")
    args += [str(tmp)]
    try:
        run_ffmpeg(ffmpeg_bin, args)
        if tmp.stat().st_size == 0:
            raise FFmpegError("Remux produced an empty file; discarded.")
        tmp.replace(dest)
        return dest
    except Exception:
        tmp.unlink(missing_ok=True)
        raise