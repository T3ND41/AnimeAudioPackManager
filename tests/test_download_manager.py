"""DownloadManager tests: duplicate prevention and job lifecycle on a temp DB."""
import shutil
import subprocess
import time

import pytest

from app.database import Database
from core.download_manager import DownloadManager, JobRequest
from core.season_manager import SeasonManager

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(
    not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe not installed")


def wait_for_jobs(dm: DownloadManager, db: Database, limit_s: float = 60.0) -> None:
    """Poll until every job reaches a terminal state, or fail the test.
    (Never waits forever; Queue.join with poison pills can hang.)"""
    deadline = time.monotonic() + limit_s
    while time.monotonic() < deadline:
        rows = db.query("SELECT status FROM download_jobs")
        if rows and all(r["status"] in ("done", "failed", "cancelled") for r in rows):
            return
        time.sleep(0.2)
    pytest.fail("Jobs did not finish within the time limit")


@pytest.fixture()
def env(tmp_path):
    db = Database(tmp_path / "test.db")
    seasons = SeasonManager(db, FFPROBE)
    dm = DownloadManager(db, seasons, ffmpeg_bin=FFMPEG, ffprobe_bin=FFPROBE,
                         max_workers=2)
    video = tmp_path / "Test - 001.mkv"
    subprocess.run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
        "-f", "lavfi", "-i", "sine=frequency=880:duration=1",
        "-map", "0:a", "-map", "1:a", "-c:a", "aac", "-b:a", "32k",
        "-metadata:s:a:0", "language=eng",
        "-metadata:s:a:1", "language=jpn",
        str(video),
    ], check=True)
    series_id = seasons.add_series("Test Series")
    season_id = seasons.add_season(series_id, 1)
    ep_id = seasons.add_episode(season_id, 1)
    vf_id = seasons.attach_video(ep_id, str(video))
    seasons.inspect_and_store(vf_id)
    yield db, seasons, dm, tmp_path, video, ep_id, vf_id
    dm.stop()
    db.close()


def _request(ep_id, vf_id, tmp_path, lang="eng", idx=1):
    return JobRequest(ep_id, vf_id, idx, lang, tmp_path / f"out.{lang}.mka")


def test_duplicate_prevention(env):
    db, seasons, dm, tmp_path, video, ep_id, vf_id = env
    dm.enqueue(_request(ep_id, vf_id, tmp_path))
    second = dm.enqueue(_request(ep_id, vf_id, tmp_path))
    assert second is None


def test_job_runs_and_records_pack(env):
    db, seasons, dm, tmp_path, video, ep_id, vf_id = env
    job_id = dm.enqueue(_request(ep_id, vf_id, tmp_path))
    assert job_id is not None
    dm.start()
    wait_for_jobs(dm, db)
    dm.stop()
    row = db.query("SELECT * FROM download_jobs WHERE id=?", (job_id,))[0]
    assert row["status"] == "done"
    pack = db.query("SELECT * FROM audio_packs")
    assert len(pack) == 1 and pack[0]["status"] == "ok"


def test_missing_source_video_fails_cleanly(env):
    db, seasons, dm, tmp_path, video, ep_id, vf_id = env
    Path = type(video)
    video.unlink()          # simulate a disconnected drive
    job_id = dm.enqueue(_request(ep_id, vf_id, tmp_path))
    assert job_id is not None
    dm.start()
    wait_for_jobs(dm, db)
    dm.stop()
    row = db.query("SELECT * FROM download_jobs WHERE id=?", (job_id,))[0]
    assert row["status"] == "failed"
    assert "missing on disk" in (row["error"] or "")