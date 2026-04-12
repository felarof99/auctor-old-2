"""Render the team productivity report — text, terminal chart, or JSON."""
from __future__ import annotations

from datetime import datetime

from auctor.aggregate import EmployeeStats
from auctor.git_stats import Commit
from auctor.time_window import TimeWindow


def render_summary(stats: dict[str, EmployeeStats], window: TimeWindow) -> str:
    """Build a text leaderboard, sorted by lines touched descending."""
    lines: list[str] = ["", f"  auctor — {window}", ""]
    if not stats:
        lines.append("  No commits in this window.")
        lines.append("")
        return "\n".join(lines)

    rows = sorted(stats.values(), key=lambda e: e.total_loc, reverse=True)
    name_w = max(len("Engineer"), max(len(e.name) for e in rows))
    header = (
        f"  {'Engineer'.ljust(name_w)}  "
        f"{'Commits':>8}  {'PRs':>5}  "
        f"{'+LOC':>8}  {'-LOC':>8}  {'Net':>9}  "
        f"{'Active':>6}  {'Avg LOC':>8}"
    )
    divider = "  " + "-" * (len(header) - 2)
    lines.append(header)
    lines.append(divider)
    for e in rows:
        lines.append(
            f"  {e.name.ljust(name_w)}  "
            f"{e.total_commits:>8}  "
            f"{e.total_merges:>5}  "
            f"{e.total_insertions:>8}  "
            f"{e.total_deletions:>8}  "
            f"{e.net_loc:>+9}  "
            f"{e.active_days:>6}  "
            f"{e.avg_loc_per_day:>8.0f}"
        )
    # Totals row
    total_commits = sum(e.total_commits for e in rows)
    total_merges = sum(e.total_merges for e in rows)
    total_ins = sum(e.total_insertions for e in rows)
    total_del = sum(e.total_deletions for e in rows)
    total_active = sum(e.active_days for e in rows)
    lines.append(divider)
    lines.append(
        f"  {'TOTAL'.ljust(name_w)}  "
        f"{total_commits:>8}  "
        f"{total_merges:>5}  "
        f"{total_ins:>8}  "
        f"{total_del:>8}  "
        f"{total_ins - total_del:>+9}  "
        f"{total_active:>6}  "
        f"{'':>8}"
    )
    lines.append("")
    return "\n".join(lines)


def _delta_str(current: int | float, previous: int | float) -> str:
    if previous == 0:
        return "  new" if current > 0 else "    -"
    pct = ((current - previous) / previous) * 100
    return f"{pct:>+5.0f}%"


def render_compare(
    stats: dict[str, EmployeeStats],
    prev_stats: dict[str, EmployeeStats],
    window: TimeWindow,
    prev_window: TimeWindow,
) -> str:
    """Side-by-side comparison of current vs previous period."""
    lines: list[str] = [
        "",
        f"  auctor — {window}  vs  {prev_window}",
        "",
    ]
    all_names = sorted(set(list(stats.keys()) + list(prev_stats.keys())))
    if not all_names:
        lines.append("  No commits in either period.")
        lines.append("")
        return "\n".join(lines)

    name_w = max(len("Engineer"), max(len(n) for n in all_names))
    header = (
        f"  {'Engineer'.ljust(name_w)}  "
        f"{'Commits':>8} {'Δ':>6}  "
        f"{'LOC':>8} {'Δ':>6}  "
        f"{'Score':>6} {'Δ':>6}"
    )
    divider = "  " + "─" * (len(header) - 2)
    lines.append(header)
    lines.append(divider)

    for name in all_names:
        cur = stats.get(name)
        prev = prev_stats.get(name)
        c_commits = cur.total_commits if cur else 0
        p_commits = prev.total_commits if prev else 0
        c_loc = cur.total_loc if cur else 0
        p_loc = prev.total_loc if prev else 0
        c_score = cur.total_score if cur else 0.0
        p_score = prev.total_score if prev else 0.0
        lines.append(
            f"  {name.ljust(name_w)}  "
            f"{c_commits:>8} {_delta_str(c_commits, p_commits)}  "
            f"{c_loc:>8} {_delta_str(c_loc, p_loc)}  "
            f"{c_score:>6.1f} {_delta_str(c_score, p_score)}"
        )

    lines.append(divider)
    lines.append("")
    return "\n".join(lines)


def render_leaderboard(stats: dict[str, EmployeeStats], window: TimeWindow) -> str:
    """Ranked leaderboard sorted by total work score."""
    lines: list[str] = ["", f"  auctor — {window}  (leaderboard)", ""]
    if not stats:
        lines.append("  No commits in this window.")
        lines.append("")
        return "\n".join(lines)

    rows = sorted(stats.values(), key=lambda e: e.total_score, reverse=True)
    name_w = max(len("Engineer"), max(len(e.name) for e in rows))
    header = (
        f"  {'#':>3}  {'Engineer'.ljust(name_w)}  "
        f"{'Score':>7}  {'Commits':>8}  {'LOC':>8}  "
        f"{'Active':>6}  {'Avg LOC':>8}"
    )
    divider = "  " + "-" * (len(header) - 2)
    lines.append(header)
    lines.append(divider)
    for rank, e in enumerate(rows, 1):
        lines.append(
            f"  {rank:>3}  {e.name.ljust(name_w)}  "
            f"{e.total_score:>7.2f}  "
            f"{e.total_commits:>8}  "
            f"{e.total_loc:>8}  "
            f"{e.active_days:>6}  "
            f"{e.avg_loc_per_day:>8.0f}"
        )
    lines.append(divider)
    lines.append("")
    return "\n".join(lines)


def _type_pct(emp: EmployeeStats, wtype: str) -> str:
    ts = emp.by_type.get(wtype)
    if not ts or emp.total_loc == 0:
        return "0%"
    return f"{ts.loc / emp.total_loc * 100:.0f}%"


def render_type_breakdown(stats: dict[str, EmployeeStats], window: TimeWindow) -> str:
    """Show Feature / Bug / KTLO breakdown per engineer."""
    lines: list[str] = ["", f"  auctor — {window}  (type breakdown)", ""]
    if not stats:
        lines.append("  No commits in this window.")
        lines.append("")
        return "\n".join(lines)

    rows = sorted(stats.values(), key=lambda e: e.total_loc, reverse=True)
    name_w = max(len("Engineer"), max(len(e.name) for e in rows))
    header = (
        f"  {'Engineer'.ljust(name_w)}  "
        f"{'Feature':>10}  {'Bug':>10}  {'KTLO':>10}  "
        f"{'Feat%':>6}  {'Bug%':>5}  {'KTLO%':>6}"
    )
    divider = "  " + "-" * (len(header) - 2)
    lines.append(header)
    lines.append(divider)
    for e in rows:
        feat = e.by_type.get("feature")
        bug = e.by_type.get("bug")
        ktlo = e.by_type.get("ktlo")
        lines.append(
            f"  {e.name.ljust(name_w)}  "
            f"{feat.loc if feat else 0:>10}  "
            f"{bug.loc if bug else 0:>10}  "
            f"{ktlo.loc if ktlo else 0:>10}  "
            f"{_type_pct(e, 'feature'):>6}  "
            f"{_type_pct(e, 'bug'):>5}  "
            f"{_type_pct(e, 'ktlo'):>6}"
        )
    lines.append(divider)
    lines.append("")
    return "\n".join(lines)


def render_chart(stats: dict[str, EmployeeStats], window: TimeWindow) -> None:
    """Render a terminal line chart — one series per engineer."""
    if not stats:
        return
    try:
        import plotext as plt  # type: ignore
    except ImportError:  # pragma: no cover
        print("(plotext not installed — skipping chart; run `pip install plotext`)")
        return

    days = window.all_days()
    xs = list(range(len(days)))
    labels = [d.strftime("%m-%d") for d in days]

    plt.clear_figure()
    plt.title("Lines of code per day")
    plt.xlabel("day")
    plt.ylabel("lines touched")
    for emp in sorted(stats.values(), key=lambda e: e.total_loc, reverse=True):
        plt.plot(xs, emp.series(days), label=emp.name, marker="braille")
    if len(xs) > 1:
        plt.xticks(xs, labels)
    plt.theme("pro")
    plt.plotsize(100, 22)
    plt.show()


def render_detail(
    stats: dict[str, EmployeeStats],
    window: TimeWindow,
    commits: list[Commit],
) -> str:
    """Build a text report showing individual commits grouped by engineer."""
    lines: list[str] = ["", f"  auctor — {window}  (detail)", ""]
    if not commits:
        lines.append("  No commits in this window.")
        lines.append("")
        return "\n".join(lines)

    by_author: dict[str, list[Commit]] = {}
    for c in commits:
        by_author.setdefault(c.author_name, []).append(c)

    rows = sorted(stats.values(), key=lambda e: e.total_loc, reverse=True)
    for emp in rows:
        author_commits = sorted(
            by_author.get(emp.name, []),
            key=lambda c: (c.committed_at, c.sha),
        )
        lines.append(f"  {emp.name}  ({emp.total_commits} commits, {emp.total_loc} LOC)")
        lines.append(f"  {'─' * 70}")
        for c in author_commits:
            lines.append(
                f"    {c.committed_at}  {c.repo:<20s}  "
                f"+{c.insertions:<5d} -{c.deletions:<5d}  {c.subject}"
            )
        lines.append("")

    return "\n".join(lines)


def render_json(stats: dict[str, EmployeeStats], window: TimeWindow, commits: list[Commit] | None = None) -> dict:
    """Build a JSON-serializable dict of the full report."""
    days = window.all_days()
    rows = sorted(stats.values(), key=lambda e: e.total_loc, reverse=True)

    engineers = []
    for e in rows:
        daily = []
        for d in days:
            ds = e.daily.get(d)
            daily.append({
                "date": d.isoformat(),
                "commits": ds.commits if ds else 0,
                "merges": ds.merges if ds else 0,
                "insertions": ds.insertions if ds else 0,
                "deletions": ds.deletions if ds else 0,
                "loc": ds.loc if ds else 0,
                "score": round(ds.score, 4) if ds else 0.0,
            })
        engineers.append({
            "name": e.name,
            "commits": e.total_commits,
            "merges": e.total_merges,
            "insertions": e.total_insertions,
            "deletions": e.total_deletions,
            "net_loc": e.net_loc,
            "loc": e.total_loc,
            "score": round(e.total_score, 4),
            "active_days": e.active_days,
            "avg_loc_per_day": round(e.avg_loc_per_day, 1),
            "avg_commits_per_day": round(e.avg_commits_per_day, 1),
            "repos": [
                {
                    "repo": r.repo,
                    "commits": r.commits,
                    "insertions": r.insertions,
                    "deletions": r.deletions,
                    "loc": r.loc,
                }
                for r in sorted(e.repos.values(), key=lambda r: r.loc, reverse=True)
            ],
            "by_type": {
                wt: {"commits": ts.commits, "loc": ts.loc, "insertions": ts.insertions, "deletions": ts.deletions}
                for wt, ts in sorted(e.by_type.items())
            },
            "daily": daily,
        })
        if commits is not None:
            author_commits = [c for c in commits if c.author_name == e.name]
            author_commits.sort(key=lambda c: (c.committed_at, c.sha))
            engineers[-1]["commits_detail"] = [
                {
                    "date": c.committed_at.isoformat(),
                    "repo": c.repo,
                    "sha": c.sha[:8],
                    "subject": c.subject,
                    "insertions": c.insertions,
                    "deletions": c.deletions,
                    "loc": c.loc,
                    "is_merge": c.is_merge,
                }
                for c in author_commits
            ]

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "window": {
            "start": window.start.isoformat(),
            "end": window.end.isoformat(),
            "days": window.days,
        },
        "engineers": engineers,
        "totals": {
            "commits": sum(e.total_commits for e in rows),
            "merges": sum(e.total_merges for e in rows),
            "insertions": sum(e.total_insertions for e in rows),
            "deletions": sum(e.total_deletions for e in rows),
            "net_loc": sum(e.net_loc for e in rows),
            "loc": sum(e.total_loc for e in rows),
            "score": round(sum(e.total_score for e in rows), 4),
        },
    }
