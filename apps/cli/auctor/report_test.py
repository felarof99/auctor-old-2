from datetime import date

from auctor.aggregate import DailyStats, EmployeeStats
from auctor.report import render_json, render_summary
from auctor.time_window import TimeWindow


def _window() -> TimeWindow:
    return TimeWindow(start=date(2026, 4, 5), end=date(2026, 4, 11))


def _employee(name: str, day: date, ins: int, dels: int, commits: int = 1, merges: int = 0) -> EmployeeStats:
    emp = EmployeeStats(name=name)
    emp.daily[day] = DailyStats(
        day=day, commits=commits, merges=merges, insertions=ins, deletions=dels
    )
    return emp


def test_summary_empty_mentions_window():
    out = render_summary({}, _window())
    assert "No commits" in out
    assert "2026-04-05" in out
    assert "2026-04-11" in out
    assert "7d" in out


def test_summary_lists_each_engineer():
    stats = {
        "Alice": _employee("Alice", date(2026, 4, 10), 100, 10, commits=2),
        "Bob": _employee("Bob", date(2026, 4, 10), 5, 0, commits=1),
    }
    out = render_summary(stats, _window())
    assert "Alice" in out
    assert "Bob" in out
    assert "Engineer" in out
    assert "TOTAL" in out


def test_summary_sorts_by_total_loc_descending():
    stats = {
        "Small": _employee("Small", date(2026, 4, 10), 1, 0),
        "Big": _employee("Big", date(2026, 4, 10), 500, 0),
    }
    out = render_summary(stats, _window())
    assert out.index("Big") < out.index("Small")


def test_summary_totals_row_sums_everyone():
    stats = {
        "Alice": _employee("Alice", date(2026, 4, 10), 100, 10, commits=2, merges=1),
        "Bob": _employee("Bob", date(2026, 4, 10), 50, 5, commits=1),
    }
    out = render_summary(stats, _window())
    # totals: 3 commits, 1 PR, 150 ins, 15 dels, net +135
    assert "3" in out
    assert "150" in out
    assert "+135" in out


def test_render_json_structure():
    stats = {
        "Alice": _employee("Alice", date(2026, 4, 10), 100, 10, commits=2, merges=1),
        "Bob": _employee("Bob", date(2026, 4, 10), 50, 5, commits=1),
    }
    result = render_json(stats, _window())
    assert "generated_at" in result
    assert result["window"] == {"start": "2026-04-05", "end": "2026-04-11", "days": 7}
    assert len(result["engineers"]) == 2
    assert result["engineers"][0]["name"] == "Alice"
    assert result["engineers"][0]["insertions"] == 100
    assert result["engineers"][0]["deletions"] == 10
    assert result["engineers"][0]["net_loc"] == 90
    assert len(result["engineers"][0]["daily"]) == 7
    assert result["totals"]["commits"] == 3
    assert result["totals"]["insertions"] == 150
    assert result["totals"]["net_loc"] == 135


def test_render_json_empty():
    result = render_json({}, _window())
    assert result["engineers"] == []
    assert result["totals"]["commits"] == 0
