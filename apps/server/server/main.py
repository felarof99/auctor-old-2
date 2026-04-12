"""auctor server — collect git stats with AI complexity scoring.

Runs the auctor CLI pipeline, enhances each commit with AI complexity
classification via Claude Agent SDK, and writes scored JSON output.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "cli"))

from auctor.aggregate import aggregate
from auctor.config import load_config
from auctor.git_stats import collect_commits
from auctor.scoring import COMPLEXITY_SCORES, work_score
from auctor.time_window import parse_window

from server.classifier import classify_commits


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="auctor-server",
        description="Collect git stats with AI complexity scoring.",
    )
    p.add_argument(
        "-c", "--config", type=Path,
        help="Path to auctor.yaml.",
    )
    p.add_argument(
        "-w", "--window", default="-7d",
        help="Time window (default: -7d).",
    )
    p.add_argument(
        "-o", "--output", type=Path,
        help="Write JSON output to file.",
    )
    p.add_argument(
        "--skip-ai", action="store_true",
        help="Skip AI classification, use LOC-only scoring.",
    )
    return p


async def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        window = parse_window(args.window)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    try:
        config = load_config(args.config)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not config.repos:
        print("error: no repos configured.", file=sys.stderr)
        return 2

    all_commits = []
    for repo in config.repos:
        try:
            commits = collect_commits(
                repo, window.start, window.end, all_branches=config.all_branches
            )
        except (FileNotFoundError, RuntimeError) as e:
            print(f"warning: skipping {repo}: {e}", file=sys.stderr)
            continue

        for c in commits:
            c.author_name = config.normalize_author(c.author_email, c.author_name)
        commits = [c for c in commits if not config.is_excluded(c.author_name)]

        if not args.skip_ai and commits:
            print(f"classifying {len(commits)} commits in {repo}...", file=sys.stderr)
            classifications = await classify_commits(
                repo, [c.sha for c in commits]
            )
            for c in commits:
                cls = classifications.get(c.sha)
                if cls:
                    c._complexity = cls.complexity
                    c._reasoning = cls.reasoning

        all_commits.extend(commits)

    # Re-aggregate with AI complexity scores
    from auctor.aggregate import DailyStats, EmployeeStats
    by_author: dict[str, EmployeeStats] = {}
    for c in all_commits:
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

        complexity = getattr(c, "_complexity", "medium")
        day_stats.score += work_score(c.loc, complexity)

    stats = by_author
    days = window.all_days()
    rows = sorted(stats.values(), key=lambda e: e.total_score, reverse=True)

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

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "ai_scored": not args.skip_ai,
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

    text = json.dumps(payload, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n")
        print(f"wrote {args.output}", file=sys.stderr)
    else:
        print(text)

    return 0


def main() -> None:
    raise SystemExit(asyncio.run(run()))


if __name__ == "__main__":
    main()
