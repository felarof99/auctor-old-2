from datetime import date

from auctor.aggregate import aggregate
from auctor.git_stats import Commit


def _commit(author: str, day: date, ins: int, dels: int, is_merge: bool = False) -> Commit:
    return Commit(
        repo="r",
        sha="x",
        author_name=author,
        author_email=f"{author.lower()}@x.com",
        committed_at=day,
        subject="test",
        insertions=ins,
        deletions=dels,
        is_merge=is_merge,
    )


def test_aggregate_groups_by_author():
    """Tests that commits from different authors are grouped into separate EmployeeStats entries."""
    commits = [
        _commit("Alice", date(2026, 4, 10), 10, 2),
        _commit("Alice", date(2026, 4, 11), 5, 1),
        _commit("Bob", date(2026, 4, 10), 3, 0),
    ]
    result = aggregate(commits)
    assert set(result.keys()) == {"Alice", "Bob"}
    assert result["Alice"].total_commits == 2
    assert result["Alice"].total_insertions == 15
    assert result["Alice"].total_deletions == 3
    assert result["Alice"].net_loc == 12
    assert result["Bob"].total_commits == 1


def test_aggregate_buckets_by_day():
    """Tests that commits on the same day are bucketed into a single DailyStats entry."""
    commits = [
        _commit("Alice", date(2026, 4, 10), 10, 0),
        _commit("Alice", date(2026, 4, 10), 3, 1),
        _commit("Alice", date(2026, 4, 11), 7, 0),
    ]
    result = aggregate(commits)
    alice = result["Alice"]
    day_a = alice.daily[date(2026, 4, 10)]
    day_b = alice.daily[date(2026, 4, 11)]
    assert day_a.commits == 2
    assert day_a.insertions == 13
    assert day_a.deletions == 1
    assert day_a.loc == 14
    assert day_b.commits == 1
    assert day_b.insertions == 7


def test_aggregate_counts_merges_separately():
    """Tests that merge commits increment both total_commits and total_merges."""
    commits = [
        _commit("Alice", date(2026, 4, 10), 0, 0, is_merge=True),
        _commit("Alice", date(2026, 4, 10), 5, 0),
    ]
    result = aggregate(commits)
    assert result["Alice"].total_merges == 1
    assert result["Alice"].total_commits == 2


def test_empty_commits_returns_empty_dict():
    """Tests that aggregating an empty commit list returns an empty dict."""
    assert aggregate([]) == {}


def test_series_zero_fills_missing_days():
    """Tests that series() returns zero for days with no commits."""
    commits = [_commit("Alice", date(2026, 4, 10), 5, 0)]
    result = aggregate(commits)
    series = result["Alice"].series(
        [date(2026, 4, 9), date(2026, 4, 10), date(2026, 4, 11)]
    )
    assert series == [0, 5, 0]


def test_repo_breakdown():
    """Tests that commits from different repos are tracked in separate RepoStats entries."""
    commits = [
        _commit("Alice", date(2026, 4, 10), 10, 2),
        Commit(repo="other-repo", sha="y", author_name="Alice",
               author_email="alice@x.com", committed_at=date(2026, 4, 10),
               subject="test", insertions=20, deletions=5, is_merge=False),
    ]
    result = aggregate(commits)
    alice = result["Alice"]
    assert len(alice.repos) == 2
    assert alice.repos["r"].commits == 1
    assert alice.repos["r"].loc == 12
    assert alice.repos["other-repo"].commits == 1
    assert alice.repos["other-repo"].loc == 25


def test_active_days_and_averages():
    """Tests that active_days counts days with commits and averages divide by active days."""
    commits = [
        _commit("Alice", date(2026, 4, 10), 10, 2),
        _commit("Alice", date(2026, 4, 10), 8, 0),
        _commit("Alice", date(2026, 4, 11), 5, 1),
    ]
    result = aggregate(commits)
    alice = result["Alice"]
    assert alice.active_days == 2
    assert alice.avg_loc_per_day == (10 + 2 + 8 + 0 + 5 + 1) / 2
    assert alice.avg_commits_per_day == 3 / 2


def test_work_type_tracking():
    """Tests that commits are classified into feature/bug/ktlo TypeStats based on subject prefix."""
    commits = [
        Commit(repo="r", sha="a", author_name="Alice", author_email="a@x.com",
               committed_at=date(2026, 4, 10), subject="feat: login",
               insertions=100, deletions=10, is_merge=False),
        Commit(repo="r", sha="b", author_name="Alice", author_email="a@x.com",
               committed_at=date(2026, 4, 10), subject="fix: crash",
               insertions=5, deletions=2, is_merge=False),
        Commit(repo="r", sha="c", author_name="Alice", author_email="a@x.com",
               committed_at=date(2026, 4, 10), subject="docs: readme",
               insertions=3, deletions=0, is_merge=False),
    ]
    result = aggregate(commits)
    alice = result["Alice"]
    assert alice.by_type["feature"].commits == 1
    assert alice.by_type["feature"].loc == 110
    assert alice.by_type["bug"].commits == 1
    assert alice.by_type["bug"].loc == 7
    assert alice.by_type["ktlo"].commits == 1
    assert alice.by_type["ktlo"].loc == 3
