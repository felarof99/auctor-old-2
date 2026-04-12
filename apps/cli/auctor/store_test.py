import tempfile
from datetime import date
from pathlib import Path

from auctor.store import list_snapshots, load_snapshot, load_snapshots_for_range, save_snapshot


def _sample_payload(start: str = "2026-04-05", end: str = "2026-04-11") -> dict:
    return {
        "generated_at": "2026-04-11T20:00:00",
        "window": {"start": start, "end": end, "days": 7},
        "engineers": [{"name": "Alice", "loc": 100}],
        "totals": {"commits": 5, "loc": 100},
    }


def test_save_and_load_snapshot():
    """Tests that a snapshot can be saved and loaded back with correct payload data."""
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "test.db"
        payload = _sample_payload()
        snap_id = save_snapshot(payload, db_path=db)
        assert snap_id >= 1
        loaded = load_snapshot(snap_id, db_path=db)
        assert loaded is not None
        assert loaded["totals"]["commits"] == 5


def test_list_snapshots():
    """Tests that list_snapshots returns all snapshots ordered most recent first."""
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "test.db"
        save_snapshot(_sample_payload(), db_path=db)
        save_snapshot(_sample_payload("2026-04-12", "2026-04-18"), db_path=db)
        snaps = list_snapshots(db_path=db)
        assert len(snaps) == 2
        assert snaps[0]["window_start"] == "2026-04-12"  # most recent first


def test_load_snapshot_missing():
    """Tests that loading a nonexistent snapshot ID returns None."""
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "test.db"
        assert load_snapshot(999, db_path=db) is None


def test_load_snapshots_for_range():
    """Tests that load_snapshots_for_range filters snapshots by overlapping date range."""
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "test.db"
        save_snapshot(_sample_payload("2026-04-05", "2026-04-11"), db_path=db)
        save_snapshot(_sample_payload("2026-04-12", "2026-04-18"), db_path=db)
        results = load_snapshots_for_range(
            date(2026, 4, 10), date(2026, 4, 15), db_path=db
        )
        assert len(results) == 2
        results_narrow = load_snapshots_for_range(
            date(2026, 4, 1), date(2026, 4, 4), db_path=db
        )
        assert len(results_narrow) == 0
