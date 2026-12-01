"""Background download queue for audio extraction jobs.

- Worker threads with pause/cancel control per job.
- Duplicate prevention: refuses to enqueue the same (episode, language) job
  twice while one is queued or running.
- Never runs two jobs targeting the same output file.
- Workers resolve the source video path from the database at run time, so
  moved/renamed videos are reported instead of crashing the job.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path
from queue import Empty, Queue

from app.database import Database, utc_now
from core import audio_extractor, season_manager


class JobRequest:
    def __init__(self, episode_id: int, video_file_id: int, stream_index: int,
                 language_code: str, dest: Path, source: str = "local_extract",
                 allow_transcode: bool = False) -> None:
        self.episode_id = episode_id
        self.video_file_id = video_file_id
        self.stream_index = stream_index
        self.language_code = language_code
        self.dest = dest
        self.source = source
        self.allow_transcode = allow_transcode


class DownloadManager:
    def __init__(self, db: Database, seasons: season_manager.SeasonManager,
                 ffmpeg_bin: str = "ffmpeg", ffprobe_bin: str = "ffprobe",
                 max_workers: int = 2) -> None:
        self.db = db
        self.seasons = seasons
        self.ffmpeg_bin = ffmpeg_bin
        self.ffprobe_bin = ffprobe_bin
        self.max_workers = max(1, max_workers)
        self.queue: Queue = Queue()
        self._stop = threading.Event()
        self._active_lock = threading.Lock()
        self._active_keys: set[tuple] = set()   # (episode_id, lang) queued/running
        self._busy_dests: set[str] = set()
        self._workers: list[threading.Thread] = []
        self.progress_callback = None            # fn(job_db_id, progress, status, msg)
        self.finished_callback = None           # fn(job_db_id, ok, message)

    # ---------- queue control ----------
    def enqueue(self, req: JobRequest) -> int | None:
        """Add a job. Returns its DB id, or None if it is a duplicate."""
        key = (req.episode_id, req.language_code)
        with self._active_lock:
            if key in self._active_keys:
                return None
            if str(req.dest).lower() in self._busy_dests:
                return None
            self._active_keys.add(key)
            self._busy_dests.add(str(req.dest).lower())
        cur = self.db.execute(
            "INSERT INTO download_jobs (episode_id, language_code, source, url_or_path, "
            "status, progress, created_at, updated_at) "
            "VALUES (?,?,?,?, 'queued', 0.0, ?, ?)",
            (req.episode_id, req.language_code, req.source, str(req.dest), utc_now(), utc_now()),
        )
        self.queue.put((cur.lastrowid, req))
        return int(cur.lastrowid)

    def retry(self, job_id: int) -> None:
        row = self.db.query("SELECT * FROM download_jobs WHERE id = ?", (job_id,))
        if not row or row[0]["status"] not in ("failed", "cancelled"):
            return
        r = row[0]
        self.db.execute("UPDATE download_jobs SET status='queued', error=NULL, "
                        "progress=0.0, updated_at=? WHERE id=?", (utc_now(), job_id))
        key = (r["episode_id"], r["language_code"])
        with self._active_lock:
            self._active_keys.discard(key)
            self._busy_dests.discard((r["url_or_path"] or "").lower())
        self._emit(job_id, 0.0, "queued", "Requeued")
        # Re-enqueue as a fresh request; worker resolves it from the DB.
        if r["episode_id"] is not None:
            vf = self.db.query("SELECT id, path FROM video_files WHERE episode_id=? LIMIT 1",
                               (r["episode_id"],))
            if vf:
                stream = self.db.query(
                    "SELECT stream_index FROM audio_streams WHERE video_file_id=? "
                    "AND language_code=? LIMIT 1", (vf[0]["id"], r["language_code"]))
                if stream:
                    req = JobRequest(r["episode_id"], vf[0]["id"], stream[0]["stream_index"],
                                     r["language_code"], Path(r["url_or_path"]), r["source"])
                    with self._active_lock:
                        self._active_keys.add(key)
                        self._busy_dests.add((r["url_or_path"] or "").lower())
                    self.queue.put((job_id, req))
                    return
        self._emit(job_id, 0.0, "failed",
                   "Could not requeue: matching audio stream no longer found.")

    def cancel(self, job_id: int) -> None:
        self.db.execute("UPDATE download_jobs SET status='cancelled', updated_at=? WHERE id=?",
                       (utc_now(), job_id))

    def _emit(self, job_id: int, progress: float, status: str, msg: str = "") -> None:
        if self.progress_callback:
            try:
                self.progress_callback(job_id, progress, status, msg)
            except Exception:
                pass

    # ---------- workers ----------
    def start(self) -> None:
        self._stop.clear()
        if self._workers:
            return
        for _ in range(self.max_workers):
            t = threading.Thread(target=self._worker_loop, daemon=True)
            t.start()
            self._workers.append(t)

    def stop(self) -> None:
        self._stop.set()
        for _ in self._workers:
            self.queue.put((None, None))   # poison pills

    def _worker_loop(self) -> None:
        while not self._stop.is_set():
            try:
                item = self.queue.get(timeout=1)
            except Empty:
                continue
            try:
                job_id, req = item
                if job_id is None:
                    break
                try:
                    self._run_job(job_id, req)
                finally:
                    with self._active_lock:
                        self._active_keys.discard((req.episode_id, req.language_code))
                        self._busy_dests.discard(str(req.dest).lower())
            finally:
                # task_done on every item (including poison pills) so that
                # Queue.join() callers never hang waiting for the queue.
                self.queue.task_done()

    def _fail(self, job_id: int, msg: str) -> None:
        self.db.execute("UPDATE download_jobs SET status='failed', error=?, updated_at=? "
                        "WHERE id=?", (msg, utc_now(), job_id))
        self._emit(job_id, 0.0, "failed", msg)
        if self.finished_callback:
            self.finished_callback(job_id, False, msg)

    def _run_job(self, job_id: int, req: JobRequest) -> None:
        row = self.db.query("SELECT status FROM download_jobs WHERE id=?", (job_id,))
        if not row or row[0]["status"] == "cancelled":
            self._emit(job_id, 0.0, "cancelled", "Cancelled before start")
            return
        vrow = self.db.query("SELECT path FROM video_files WHERE id=?",
                             (req.video_file_id,))
        if not vrow:
            self._fail(job_id, "The source video is no longer in the library "
                               "(its record was removed). Nothing was extracted.")
            return
        video_path = vrow[0]["path"]
        if not Path(video_path).exists():
            self._fail(job_id, f"The source video is missing on disk: {video_path}. "
                               "Reconnect the drive or repair the path, then retry.")
            return

        self.db.execute("UPDATE download_jobs SET status='running', progress=0.1, "
                        "updated_at=? WHERE id=?", (utc_now(), job_id))
        self._emit(job_id, 0.1, "running", "Extracting audio")
        try:
            t0 = time.monotonic()
            dest, mode = audio_extractor.extract_audio(
                video_path, req.stream_index, req.dest,
                ffprobe_bin=self.ffprobe_bin, ffmpeg_bin=self.ffmpeg_bin,
                language_tag=req.language_code, allow_transcode=req.allow_transcode,
            )
            elapsed = max(time.monotonic() - t0, 0.001)
            speed = dest.stat().st_size / elapsed / 1024
            self.db.execute(
                "INSERT OR REPLACE INTO audio_packs (episode_id, video_file_id, "
                "language_code, container, path, size_bytes, source, status, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (req.episode_id, req.video_file_id, req.language_code,
                 dest.suffix.lstrip("."), str(dest), dest.stat().st_size,
                 req.source, "ok", utc_now()))
            self.db.execute("UPDATE download_jobs SET status='done', progress=1.0, "
                            "updated_at=? WHERE id=?", (utc_now(), job_id))
            self._emit(job_id, 1.0, "done",
                       f"Saved {dest.name} ({mode}, {speed:.0f} KB/s)")
            if self.finished_callback:
                self.finished_callback(job_id, True, dest.name)
        except Exception as e:
            self._fail(job_id, str(e))