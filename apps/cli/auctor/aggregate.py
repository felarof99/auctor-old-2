"""Aggregate commits into per-engineer daily stats."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from auctor.git_stats import Commit
from auctor.scoring import WORK_TYPES, classify_complexity, classify_work_type, work_score


@dataclass
class DailyStats:
    day: date
    commits: int = 0
    merges: int = 0
    insertions: int = 0
    deletions: int = 0
    score: float = 0.0

    @property
    def loc(self) -> int:
        """Lines touched that day (insertions + deletions)."""
        return self.insertions + self.deletions


@dataclass
class RepoStats:
    repo: str
    commits: int = 0
    insertions: int = 0
    deletions: int = 0

    @property
    def loc(self) -> int:
        return self.insertions + self.deletions


@dataclass
class TypeStats:
    commits: int = 0
    insertions: int = 0
    deletions: int = 0

    @property
    def loc(self) -> int:
        return self.insertions + self.deletions


@dataclass
class EmployeeStats:
    name: str
    daily: dict[date, DailyStats] = field(default_factory=dict)
    repos: dict[str, RepoStats] = field(default_factory=dict)
    by_type: dict[str, TypeStats] = field(default_factory=dict)

    @property
    def total_commits(self) -> int:
        return sum(d.commits for d in self.daily.values())

    @property
    def total_merges(self) -> int:
        return sum(d.merges for d in self.daily.values())

    @property
    def total_insertions(self) -> int:
        return sum(d.insertions for d in self.daily.values())

    @property
    def total_deletions(self) -> int:
        return sum(d.deletions for d in self.daily.values())

    @property
    def total_loc(self) -> int:
        return self.total_insertions + self.total_deletions

    @property
    def net_loc(self) -> int:
        return self.total_insertions - self.total_deletions

    @property
    def active_days(self) -> int:
        return sum(1 for d in self.daily.values() if d.commits > 0)

    @property
    def avg_loc_per_day(self) -> float:
        return self.total_loc / self.active_days if self.active_days else 0.0

    @property
    def avg_commits_per_day(self) -> float:
        return self.total_commits / self.active_days if self.active_days else 0.0

    @property
    def total_score(self) -> float:
        return sum(d.score for d in self.daily.values())

    def series(self, days: list[date]) -> list[int]:
        """LOC-per-day for the given days, zero-filled for missing days."""
        out: list[int] = []
        for d in days:
            stats = self.daily.get(d)
            out.append(stats.loc if stats else 0)
        return out

    def score_series(self, days: list[date]) -> list[float]:
        """Score-per-day for the given days, zero-filled for missing days."""
        return [self.daily[d].score if d in self.daily else 0.0 for d in days]


def aggregate(commits: list[Commit]) -> dict[str, EmployeeStats]:
    """Group commits by author name, then by calendar day."""
    by_author: dict[str, EmployeeStats] = {}
    for c in commits:
        emp = by_author.get(c.author_name)
        if emp is None:
            emp = EmployeeStats(name=c.author_name)
            by_author[c.author_name] = emp
        day_stats = emp.daily.get(c.committed_at)
        if day_stats is None:
            day_stats = DailyStats(day=c.committed_at)
            emp.daily[c.committed_at] = day_stats
        day_stats.commits += 1
        if c.is_merge:
            day_stats.merges += 1
        day_stats.insertions += c.insertions
        day_stats.deletions += c.deletions
        day_stats.score += work_score(c.loc, classify_complexity(c.subject))
        repo_stats = emp.repos.get(c.repo)
        if repo_stats is None:
            repo_stats = RepoStats(repo=c.repo)
            emp.repos[c.repo] = repo_stats
        repo_stats.commits += 1
        repo_stats.insertions += c.insertions
        repo_stats.deletions += c.deletions
        wt = classify_work_type(c.subject)
        type_stats = emp.by_type.get(wt)
        if type_stats is None:
            type_stats = TypeStats()
            emp.by_type[wt] = type_stats
        type_stats.commits += 1
        type_stats.insertions += c.insertions
        type_stats.deletions += c.deletions
    return by_author
