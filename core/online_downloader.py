"""yt-dlp based online audio-only downloader.

Policy (strict):
- Inspects formats with yt-dlp and lists audio-only formats for confirmation.
- NEVER selects video-containing formats.
- NEVER attempts to bypass DRM, paywalls, logins, or regional blocks; if a
  source requires auth or reports DRM, it is reported to the user instead.
- Kept fully separate from the local extraction module.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


class OnlineSourceError(RuntimeError):
    pass


class OnlineDownloader:
    def __init__(self, ytdlp_bin: str = "yt-dlp") -> None:
        self.ytdlp_bin = ytdlp_bin

    def _run(self, args: list[str], timeout: int = 300) -> str:
        try:
            proc = subprocess.run(
                [self.ytdlp_bin, *args],
                capture_output=True, text=True, timeout=timeout,
                encoding="utf-8", errors="replace",
            )
        except FileNotFoundError:
            raise OnlineSourceError(
                f"yt-dlp not found at '{self.ytdlp_bin}'. Install it "
                "(https://github.com/yt-dlp/yt-dlp) or set the path in Settings."
            ) from None
        except subprocess.TimeoutExpired:
            raise OnlineSourceError("yt-dlp timed out while reading the source.") from None
        return proc.stdout + ("\n" + proc.stderr if proc.stderr else "")

    def inspect_url(self, url: str) -> dict:
        """List available audio-only formats and languages. Returns a dict:
        {title, is_drm, requires_auth, audio_formats: [{format_id, language,
        codec, ext, abr, note}]}. Raises OnlineSourceError with a clear message."""
        out = self._run([
            "--dump-single-json", "--no-warnings", "--skip-download",
            "--no-playlist", url,
        ])
        try:
            data = json.loads(out.strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            raise OnlineSourceError(
                "Could not read this source. It may require a login, be "
                "DRM-protected, or unsupported by yt-dlp. The app will not "
                "attempt to bypass any access restriction."
            ) from None

        formats = []
        for f in data.get("formats", []):
            vcodec = f.get("vcodec") or "none"
            acodec = f.get("acodec") or "none"
            if vcodec != "none" or acodec == "none":
                continue                       # skip video-only & video+audio
            lang = f.get("language") or data.get("language") or None
            formats.append({
                "format_id": f.get("format_id"),
                "language": lang,
                "codec": acodec,
                "ext": f.get("ext"),
                "abr": f.get("abr"),
                "note": f.get("format_note", ""),
            })
        return {
            "title": data.get("title"),
            "is_drm": bool(data.get("has_drm") or any(
                (f.get("drm") or (f.get("protocol") or "").startswith("drm"))
                for f in data.get("formats", []))),
            "requires_auth": bool(data.get("_auth_required") or data.get("channel_is_member_only")),
            "audio_formats": formats,
        }

    def download_audio(self, url: str, format_id: str, dest_dir: Path,
                       dest_name: str) -> Path:
        """Download a confirmed audio-only format. Refuses DRM/auth-protected sources."""
        info = self.inspect_url(url)
        if info["is_drm"] or info["requires_auth"]:
            raise OnlineSourceError(
                "This source is DRM-protected or requires authentication. "
                "Downloading it is not supported and access controls will not be bypassed."
            )
        if not any(f["format_id"] == format_id for f in info["audio_formats"]):
            raise OnlineSourceError(
                "The requested audio-only format is no longer available. "
                "Re-inspect the source and pick a format again."
            )
        dest_dir.mkdir(parents=True, exist_ok=True)
        out = self._run([
            "-f", format_id,
            "-o", str(dest_dir / f"{dest_name}.%(ext)s"),
            "--no-playlist", "--no-warnings", url,
        ], timeout=7200)
        matches = list(dest_dir.glob(f"{dest_name}.*"))
        matches = [m for m in matches if m.suffix != ".part"]
        if not matches:
            raise OnlineSourceError(
                "Download did not produce an audio file. The source may have "
                "become unavailable; nothing was saved."
            )
        return matches[0]