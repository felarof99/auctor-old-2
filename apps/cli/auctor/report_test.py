from datetime import date

from auctor.aggregate import DailyStats, EmployeeStats
from auctor.git_stats import Commit
from auctor.report import render_compare, render_detail, render_json, render_summary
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
    """Tests that an empty stats dict renders a 'No commits' message with the window dates."""
    out = render_summary({}, _window())
    assert "No commits" in out
    assert "2026-04-05" in out
    assert "2026-04-11" in out
    assert "7d" in out


def test_summary_lists_each_engineer():
    """Tests that the text summary includes every engineer name, header, and totals row."""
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
    """Tests that engineers are sorted by total LOC with highest first."""
    stats = {
        "Small": _employee("Small", date(2026, 4, 10), 1, 0),
        "Big": _employee("Big", date(2026, 4, 10), 500, 0),
    }
    out = render_summary(stats, _window())
    assert out.index("Big") < out.index("Small")


def test_summary_totals_row_sums_everyone():
    """Tests that the TOTAL row sums commits, insertions, and deletions across all engineers."""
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
    """Tests that render_json produces correct window, engineer fields, active_days, and totals."""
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
    assert result["engineers"][0]["active_days"] == 1
    assert result["engineers"][0]["avg_loc_per_day"] == 110.0
    assert result["engineers"][0]["avg_commits_per_day"] == 2.0
    assert len(result["engineers"][0]["daily"]) == 7
    assert result["totals"]["commits"] == 3
    assert result["totals"]["insertions"] == 150
    assert result["totals"]["net_loc"] == 135


def test_render_json_empty():
    """Tests that render_json with no engineers returns empty lists and zero totals."""
    result = render_json({}, _window())
    assert result["engineers"] == []
    assert result["totals"]["commits"] == 0


def _commit(author: str, day, repo: str, ins: int, dels: int, subject: str = "test") -> Commit:
    return Commit(
        repo=repo, sha="abc12345", author_name=author,
        author_email=f"{author.lower()}@x.com", committed_at=day,
        subject=subject, insertions=ins, deletions=dels, is_merge=False,
    )


def test_render_detail_groups_by_engineer():
    """Tests that detail view groups commits by engineer and shows subjects and repos."""
    commits = [
        _commit("Alice", date(2026, 4, 10), "repo-a", 50, 5, "feat: add login"),
        _commit("Bob", date(2026, 4, 10), "repo-b", 10, 0, "fix: typo"),
    ]
    stats = {
        "Alice": _employee("Alice", date(2026, 4, 10), 50, 5),
        "Bob": _employee("Bob", date(2026, 4, 10), 10, 0),
    }
    out = render_detail(stats, _window(), commits)
    assert "Alice" in out
    assert "Bob" in out
    assert "feat: add login" in out
    assert "fix: typo" in out
    assert "repo-a" in out


def test_render_compare_shows_deltas():
    """Tests that compare view shows percentage deltas between current and previous period."""
    prev_w = TimeWindow(start=date(2026, 3, 29), end=date(2026, 4, 4))
    cur_stats = {
        "Alice": _employee("Alice", date(2026, 4, 10), 200, 20, commits=5),
    }
    prev_stats = {
        "Alice": _employee("Alice", date(2026, 3, 30), 100, 10, commits=2),
    }
    out = render_compare(cur_stats, prev_stats, _window(), prev_w)
    assert "Alice" in out
    assert "vs" in out
    assert "+150%" in out  # commits: 5 vs 2 = +150%


def test_render_compare_new_engineer():
    """Tests that compare view shows 'new' for engineers absent in the previous period."""
    prev_w = TimeWindow(start=date(2026, 3, 29), end=date(2026, 4, 4))
    cur_stats = {"Bob": _employee("Bob", date(2026, 4, 10), 50, 0, commits=1)}
    out = render_compare(cur_stats, {}, _window(), prev_w)
    assert "Bob" in out
    assert "new" in out


def test_render_json_with_detail():
    """Tests that render_json includes commits_detail with subject and repo when commits are passed."""
    commits = [
        _commit("Alice", date(2026, 4, 10), "repo-a", 50, 5, "feat: login"),
    ]
    stats = {"Alice": _employee("Alice", date(2026, 4, 10), 50, 5)}
    result = render_json(stats, _window(), commits)
    assert "commits_detail" in result["engineers"][0]
    detail = result["engineers"][0]["commits_detail"]
    assert len(detail) == 1
    assert detail[0]["subject"] == "feat: login"
    assert detail[0]["repo"] == "repo-a"
