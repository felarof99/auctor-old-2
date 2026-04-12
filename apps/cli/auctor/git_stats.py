"""Run `git log` on a repo and parse commits into Commit records."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

# Field separator that is extremely unlikely to appear in author names, emails,
# or commit subjects. Using a rare sentinel keeps parsing robust.
_FIELD_SEP = "\x1f"
_COMMIT_MARKER = "COMMIT"

_GIT_FORMAT = _FIELD_SEP.join(
    [_COMMIT_MARKER, "%H", "%aN", "%ae", "%aI", "%P", "%s"]
)

_SHORTSTAT_RE = re.compile(
    r"(\d+)\s+files?\s+changed"
    r"(?:,\s+(\d+)\s+insertions?\(\+\))?"
    r"(?:,\s+(\d+)\s+deletions?\(-\))?"
)


@dataclass
class Commit:
    repo: str
    sha: str
    author_name: str
    author_email: str
    committed_at: date
    subject: str
    insertions: int
    deletions: int
    is_merge: bool

    @property
    def loc(self) -> int:
        """Total lines touched (insertions + deletions)."""
        return self.insertions + self.deletions

    @property
    def net_loc(self) -> int:
        return self.insertions - self.deletions


def parse_shortstat(line: str) -> tuple[int, int]:
    """Parse ' 3 files changed, 12 insertions(+), 5 deletions(-)' → (12, 5)."""
    m = _SHORTSTAT_RE.search(line)
    if not m:
        return 0, 0
    _files, ins, dels = m.groups()
    return int(ins or 0), int(dels or 0)


def parse_git_log(output: str, repo_name: str) -> list[Commit]:
    """Parse raw `git log` output (see _GIT_FORMAT) into a list of Commits."""
    commits: list[Commit] = []
    if not output.strip():
        return commits

    # Each commit record starts with the marker line. Split on the marker and
    # reattach it so every block is self-contained.
    marker_line_prefix = _COMMIT_MARKER + _FIELD_SEP
    chunks = output.split(marker_line_prefix)
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        header, _, rest = chunk.partition("\n")
        parts = header.split(_FIELD_SEP, 5)
        if len(parts) < 6:
            continue
        sha, name, email, date_iso, parents, subject = parts
        try:
            committed_at = datetime.fromisoformat(date_iso).date()
        except ValueError:
            continue

        insertions, deletions = 0, 0
        for line in rest.splitlines():
            stripped = line.strip()
            if "file" in stripped and "changed" in stripped:
                insertions, deletions = parse_shortstat(stripped)
                break

        is_merge = len([p for p in parents.split() if p]) > 1
        commits.append(
            Commit(
                repo=repo_name,
                sha=sha,
                author_name=name,
                author_email=email,
                committed_at=committed_at,
                subject=subject,
                insertions=insertions,
                deletions=deletions,
                is_merge=is_merge,
            )
        )
    return commits


def _build_git_log_cmd(
    repo_path: str, start: date, end: date, all_branches: bool
) -> list[str]:
    # --until is exclusive of commits after the given timestamp, so push it to
    # the start of the day *after* `end` to make the window inclusive.
    until = end + timedelta(days=1)
    cmd = [
        "git",
        "-C",
        repo_path,
        "log",
        f"--since={start.isoformat()}T00:00:00",
        f"--until={until.isoformat()}T00:00:00",
        f"--format={_GIT_FORMAT}",
        "--shortstat",
    ]
    if all_branches:
        cmd.insert(4, "--all")
    return cmd


def collect_commits(
    repo_path: str,
    start: date,
    end: date,
    all_branches: bool = True,
) -> list[Commit]:
    """Run git log on `repo_path` for the given window and return commits."""
    repo = Path(repo_path).expanduser().resolve()
    if not repo.is_dir():
        raise FileNotFoundError(f"Repo path is not a directory: {repo_path}")
    if not (repo / ".git").is_dir() and not repo.name.endswith(".git"):
        raise ValueError(f"Not a git repository (no .git dir): {repo_path}")
    cmd = _build_git_log_cmd(str(repo), start, end, all_branches)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"git log failed for {repo_path}: {result.stderr.strip() or 'unknown error'}"
        )
    return parse_git_log(result.stdout, repo.name)
