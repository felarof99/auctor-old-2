"""SQLite storage for auctor report snapshots."""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

DEFAULT_DB = Path.home() / ".auctor" / "auctor.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    captured_at TEXT NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    window_days INTEGER NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshots_window
    ON snapshots(window_start, window_end);
"""


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    return conn


def save_snapshot(payload: dict, db_path: Path | None = None) -> int:
    """Persist a JSON report payload. Returns the snapshot id."""
    conn = _connect(db_path)
    window = payload.get("window", {})
    cur = conn.execute(
        "INSERT INTO snapshots (captured_at, window_start, window_end, window_days, payload) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            datetime.now().isoformat(timespec="seconds"),
            window.get("start", ""),
            window.get("end", ""),
            window.get("days", 0),
            json.dumps(payload),
        ),
    )
    conn.commit()
    snap_id = cur.lastrowid
    conn.close()
    return snap_id


def list_snapshots(db_path: Path | None = None, limit: int = 20) -> list[dict]:
    """Return recent snapshots (metadata only, no full payload)."""
    conn = _connect(db_path)
    rows = conn.execute(
        "SELECT id, captured_at, window_start, window_end, window_days "
        "FROM snapshots ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "captured_at": r[1],
            "window_start": r[2],
            "window_end": r[3],
            "window_days": r[4],
        }
        for r in rows
    ]


def load_snapshot(snap_id: int, db_path: Path | None = None) -> dict | None:
    """Load a full snapshot payload by id."""
    conn = _connect(db_path)
    row = conn.execute(
        "SELECT payload FROM snapshots WHERE id = ?", (snap_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return json.loads(row[0])


def load_snapshots_for_range(
    start: date, end: date, db_path: Path | None = None
) -> list[dict]:
    """Load all snapshots whose window overlaps the given range."""
    conn = _connect(db_path)
    rows = conn.execute(
        "SELECT id, captured_at, payload FROM snapshots "
        "WHERE window_start <= ? AND window_end >= ? "
        "ORDER BY window_start",
        (end.isoformat(), start.isoformat()),
    ).fetchall()
    conn.close()
    return [
        {"id": r[0], "captured_at": r[1], "payload": json.loads(r[2])}
        for r in rows
    ]
