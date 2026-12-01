"""Database tests against a temp database; also covers library CRUD."""
import pytest

from app.database import Database


@pytest.fixture()
def db(tmp_path):
    database = Database(tmp_path / "test.db")
    yield database
    database.close()


def test_migrations_create_tables(db):
    version = db.conn.execute("PRAGMA user_version").fetchone()[0]
    assert version >= 1
    names = {r["name"] for r in db.query(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    for expected in ("series", "seasons", "episodes", "video_files",
                     "audio_streams", "audio_packs", "download_jobs",
                     "language_metadata", "settings"):
        assert expected in names


def test_migrations_are_idempotent(db):
    # Re-running migrate on the same version must be a no-op
    db.migrate()
    assert db.conn.execute("PRAGMA user_version").fetchone()[0] >= 1


def test_series_season_episode_crud(db):
    db.execute("INSERT INTO series (title, created_at) VALUES ('Naruto', '2026-01-01')")
    sid = db.query("SELECT id FROM series WHERE title='Naruto'")[0]["id"]
    db.execute("INSERT INTO seasons (series_id, number) VALUES (?, 1)", (sid,))
    s = db.query("SELECT id FROM seasons WHERE series_id=?", (sid,))[0]
    db.execute("INSERT INTO episodes (season_id, number) VALUES (?, 1)", (s["id"],))
    eps = db.query("SELECT COUNT(*) c FROM episodes")
    assert eps[0]["c"] == 1


def test_unique_episode_per_season(db):
    db.execute("INSERT INTO series (title, created_at) VALUES ('X', '2026-01-01')")
    sid = db.query("SELECT id FROM series WHERE title='X'")[0]["id"]
    db.execute("INSERT INTO seasons (series_id, number) VALUES (?, 1)", (sid,))
    s = db.query("SELECT id FROM seasons WHERE series_id=?", (sid,))[0]
    db.execute("INSERT INTO episodes (season_id, number) VALUES (?, 1)", (s["id"],))
    with pytest.raises(Exception):
        db.conn.execute(
            "INSERT INTO episodes (season_id, number) VALUES (?, 1)", (s["id"],))