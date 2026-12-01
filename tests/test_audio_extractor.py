"""Extraction + inspection tests using legally generated local test media.

A test MKV is synthesized with FFmpeg's lavfi tone generator (two tagged audio
tracks, no downloaded content). Tests are skipped automatically if FFmpeg /
FFprobe are not installed, and they never touch real anime files.
"""
import shutil
import subprocess
import pytest

from core.audio_extractor import choose_extension, extract_audio
from core.ffprobe_engine import FFprobeError, inspect_video

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(
    not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe not installed")


@pytest.fixture(scope="module")
def sample_mkv(tmp_path_factory):
    """Generate a small MKV with two tagged audio tracks and a blank video."""
    path = tmp_path_factory.mktemp("media") / "Test Show - 001.mkv"
    subprocess.run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc2=duration=2:size=128x96:rate=10",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-f", "lavfi", "-i", "sine=frequency=880:duration=2",
        "-map", "0:v", "-map", "1:a", "-map", "2:a",
        "-c:v", "libx264", "-preset", "ultrafast",
        "-c:a", "aac", "-b:a", "64k",
        "-metadata:s:a:0", "language=eng",
        "-metadata:s:a:1", "language=jpn",
        str(path),
    ], check=True)
    return path


def test_inspection_finds_both_tracks(sample_mkv):
    info = inspect_video(sample_mkv, FFPROBE)
    codes = sorted(s.language_code for s in info.audio_streams)
    assert codes == ["eng", "jpn"]


def test_extract_english_stream_copy(sample_mkv, tmp_path):
    dest = tmp_path / "Episode 001.eng.mka"
    out, mode = extract_audio(sample_mkv, 1, dest,
                              ffprobe_bin=FFPROBE, ffmpeg_bin=FFMPEG,
                              language_tag="eng")
    assert mode == "copy"
    result = inspect_video(out, FFPROBE)
    assert len(result.audio_streams) == 1
    assert result.audio_streams[0].language_code == "eng"
    # no video stream in the output
    from core.ffprobe_engine import has_video_stream
    assert not has_video_stream(out, FFPROBE)


def test_extract_never_overwrites(sample_mkv, tmp_path):
    dest = tmp_path / "Episode 001.eng.mka"
    extract_audio(sample_mkv, 1, dest, ffprobe_bin=FFPROBE, ffmpeg_bin=FFMPEG)
    with pytest.raises(Exception):
        extract_audio(sample_mkv, 1, dest, ffprobe_bin=FFPROBE, ffmpeg_bin=FFMPEG)


def test_missing_stream_raises(sample_mkv, tmp_path):
    with pytest.raises(FFprobeError):
        extract_audio(sample_mkv, 99, tmp_path / "x.mka",
                      ffprobe_bin=FFPROBE, ffmpeg_bin=FFMPEG)


def test_choose_extension():
    assert choose_extension("aac") == "m4a"
    assert choose_extension("flac") == "flac"
    assert choose_extension("dts") == "mka"
    assert choose_extension("weirdcodec") == "mka"