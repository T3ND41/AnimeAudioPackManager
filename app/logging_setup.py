"""Logging and dependency checking.

check_dependencies() reports which external tools are available and gives
beginner-friendly install instructions for anything missing.
"""
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from app.config import logs_dir

LOGGER_NAME = "aapm"


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    if logger.handlers:
        return logger
    logger.setLevel(level)
    fh = logging.FileHandler(logs_dir() / "app.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(fh)
    sh = logging.StreamHandler()
    sh.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(sh)
    return logger


def _found(path_or_name: str) -> bool:
    if not path_or_name:
        return False
    if Path(path_or_name).exists():
        return True
    return shutil.which(path_or_name) is not None


def check_dependencies(ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
                       ytdlp: str = "yt-dlp") -> dict:
    """Check the three external tools. Returns {tool: {available, detail, hint}}."""
    results = {}
    for name, exe in (("FFmpeg", ffmpeg), ("FFprobe", ffprobe), ("yt-dlp", ytdlp)):
        if not _found(exe):
            results[name] = {
                "available": False,
                "detail": f"'{exe}' not found",
                "hint": {
                    "FFmpeg": "Install from https://ffmpeg.org/download.html "
                              "(gyan.dev builds are recommended on Windows), "
                              "then add its 'bin' folder to PATH or set the path in Settings.",
                    "FFprobe": "FFprobe ships together with FFmpeg. Install FFmpeg "
                               "from https://ffmpeg.org/download.html and it will "
                               "be available in the same folder.",
                    "yt-dlp": "Only needed for online sources. Install from "
                              "https://github.com/yt-dlp/yt-dlp (the .exe from "
                              "Releases is easiest) or: pip install yt-dlp",
                }[name],
            }
            continue
        try:
            proc = subprocess.run([exe, "-version"], capture_output=True, text=True,
                                  timeout=15)
            ver = (proc.stdout or proc.stderr or "").splitlines()[0][:80] if \
                (proc.stdout or proc.stderr) else "unknown version"
            results[name] = {"available": True, "detail": ver, "hint": ""}
        except Exception as e:
            results[name] = {"available": False, "detail": str(e)[:120],
                             "hint": "Could not run the executable."}
    return results