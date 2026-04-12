"""Render the team productivity report — text, terminal chart, or JSON."""
from __future__ import annotations

from datetime import datetime

from auctor.aggregate import EmployeeStats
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
        f"{'+LOC':>8}  {'-LOC':>8}  {'Net':>9}"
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
            f"{e.net_loc:>+9}"
        )
    # Totals row
    total_commits = sum(e.total_commits for e in rows)
    total_merges = sum(e.total_merges for e in rows)
    total_ins = sum(e.total_insertions for e in rows)
    total_del = sum(e.total_deletions for e in rows)
    lines.append(divider)
    lines.append(
        f"  {'TOTAL'.ljust(name_w)}  "
        f"{total_commits:>8}  "
        f"{total_merges:>5}  "
        f"{total_ins:>8}  "
        f"{total_del:>8}  "
        f"{total_ins - total_del:>+9}"
    )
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


def render_json(stats: dict[str, EmployeeStats], window: TimeWindow) -> dict:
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
            "daily": daily,
        })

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
