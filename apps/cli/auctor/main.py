"""auctor CLI entry point."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from auctor.aggregate import aggregate
from auctor.config import load_config
from auctor.git_stats import collect_commits
from auctor.report import (
    render_chart, render_compare, render_detail, render_json,
    render_leaderboard, render_summary, render_type_breakdown,
)
from auctor.time_window import parse_window, previous_window

# Subcommand tokens we silently accept and strip (so `auctor repo -7d` and
# `auctor report -7d` both work, in addition to plain `auctor -7d`).
_IGNORED_LEADING = {"repo", "report"}

# Window tokens like "0d", "-7d", "-14d". argparse can't parse these as
# positionals because they start with '-', so we pluck them out manually.
_WINDOW_TOKEN = re.compile(r"^-?\d+d$")

DEFAULT_WINDOW = "-7d"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="auctor",
        description=(
            "Team productivity tracking — lines of code per day per engineer "
            "across a configured list of git repos. "
            "Pass a window like '0d', '-7d', or '-14d' (default: -7d)."
        ),
    )
    p.add_argument(
        "-c",
        "--config",
        type=Path,
        help="Path to auctor.yaml. Default: search CWD upward, then ~/.auctor/.",
    )
    p.add_argument(
        "--no-chart",
        action="store_true",
        help="Print only the text summary; skip the terminal chart.",
    )
    p.add_argument(
        "--main-only",
        action="store_true",
        help="Only count commits on the default branch (overrides config.all_branches).",
    )
    p.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Output structured JSON instead of text.",
    )
    p.add_argument(
        "--detail",
        action="store_true",
        help="Show individual commits per engineer.",
    )
    p.add_argument(
        "--compare",
        action="store_true",
        help="Compare current period against the previous period of equal length.",
    )
    p.add_argument(
        "--type-breakdown",
        action="store_true",
        help="Show Feature/Bug/KTLO breakdown per engineer.",
    )
    p.add_argument(
        "--leaderboard",
        action="store_true",
        help="Show ranked leaderboard sorted by work score.",
    )
    p.add_argument(
        "--store",
        action="store_true",
        help="Save the report snapshot to SQLite (~/.auctor/auctor.db).",
    )
    p.add_argument(
        "--trend",
        type=int,
        metavar="WEEKS",
        help="Show week-over-week velocity trends from stored snapshots (e.g. --trend 4).",
    )
    p.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Write output to a file instead of stdout.",
    )
    return p


def split_window(argv: list[str]) -> tuple[str, list[str]]:
    """Pull out a leading `repo`/`report` token and the first window token.

    Returns (window_arg, remaining_argv). If no window token is present, the
    default (-7d) is returned.
    """
    argv = list(argv)
    if argv and argv[0] in _IGNORED_LEADING:
        argv = argv[1:]
    for i, tok in enumerate(argv):
        if _WINDOW_TOKEN.match(tok):
            return tok, argv[:i] + argv[i + 1 :]
    return DEFAULT_WINDOW, argv


def _collect_window(config, start, end, all_branches: bool) -> list:
    """Collect and normalize commits across all configured repos."""
    from auctor.git_stats import Commit
    result: list[Commit] = []
    for repo in config.repos:
        try:
            commits = collect_commits(repo, start, end, all_branches=all_branches)
        except (FileNotFoundError, RuntimeError, ValueError) as e:
            print(f"warning: skipping {repo}: {e}", file=sys.stderr)
            continue
        for c in commits:
            c.author_name = config.normalize_author(c.author_email, c.author_name)
        commits = [c for c in commits if not config.is_excluded(c.author_name)]
        result.extend(commits)
    return result


def run(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    window_arg, remaining = split_window(raw_argv)
    args = build_parser().parse_args(remaining)

    try:
        window = parse_window(window_arg)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    try:
        config = load_config(args.config)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not config.repos:
        print(
            "error: no repos configured. Add repo paths under `repos:` in auctor.yaml.",
            file=sys.stderr,
        )
        return 2

    use_all_branches = config.all_branches and not args.main_only
    all_commits = _collect_window(config, window.start, window.end, use_all_branches)
    stats = aggregate(all_commits)

    prev_stats = None
    prev_window_obj = None
    if args.compare:
        prev_window_obj = previous_window(window)
        prev_commits = _collect_window(
            config, prev_window_obj.start, prev_window_obj.end, use_all_branches
        )
        prev_stats = aggregate(prev_commits)

    if args.trend:
        from auctor.store import list_snapshots, load_snapshot
        snaps = list_snapshots(limit=args.trend)
        if not snaps:
            print("No stored snapshots. Run with --store first.", file=sys.stderr)
            return 2
        lines = ["", f"  auctor — velocity trend ({len(snaps)} snapshots)", ""]
        for snap_meta in reversed(snaps):
            payload = load_snapshot(snap_meta["id"])
            if not payload:
                continue
            w = payload.get("window", {})
            totals = payload.get("totals", {})
            engineers = payload.get("engineers", [])
            eng_summary = ", ".join(
                f"{e['name']}:{e.get('loc', 0)}" for e in engineers[:5]
            )
            lines.append(
                f"  {w.get('start','')} → {w.get('end','')}  "
                f"commits={totals.get('commits',0):>4}  "
                f"LOC={totals.get('loc',0):>6}  "
                f"score={totals.get('score',0):>6.1f}  "
                f"[{eng_summary}]"
            )
        lines.append("")
        text = "\n".join(lines)
        print(text)
        return 0

    if args.json_output:
        payload = render_json(stats, window, all_commits if args.detail else None)
        if args.compare and prev_stats is not None:
            payload["previous"] = render_json(prev_stats, prev_window_obj)
        text = json.dumps(payload, indent=2)
    elif args.compare and prev_stats is not None:
        text = render_compare(stats, prev_stats, window, prev_window_obj)
    elif args.leaderboard:
        text = render_leaderboard(stats, window)
    elif args.type_breakdown:
        text = render_type_breakdown(stats, window)
    elif args.detail:
        text = render_detail(stats, window, all_commits)
    else:
        text = render_summary(stats, window)

    if args.store:
        from auctor.store import save_snapshot
        payload = render_json(stats, window)
        snap_id = save_snapshot(payload)
        print(f"Snapshot #{snap_id} saved to ~/.auctor/auctor.db", file=sys.stderr)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n")
    else:
        print(text)

    if not args.json_output and not args.no_chart and not args.output:
        render_chart(stats, window)

    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
