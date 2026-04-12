from datetime import date

from auctor.git_stats import (
    _FIELD_SEP,
    Commit,
    _build_git_log_cmd,
    parse_git_log,
    parse_shortstat,
)


def _mk_output(*records: tuple[str, str, str, str, str, str]) -> str:
    """Build fake `git log` output matching auctor's _GIT_FORMAT."""
    lines = []
    for sha, name, email, date_iso, parents, subject, shortstat in records:
        header = _FIELD_SEP.join(["COMMIT", sha, name, email, date_iso, parents, subject])
        lines.append(header)
        if shortstat:
            lines.append(" " + shortstat)
        lines.append("")
    return "\n".join(lines)


def test_parse_shortstat_variants():
    """Tests that parse_shortstat handles insertions-only, deletions-only, both, and garbage input."""
    assert parse_shortstat(" 3 files changed, 12 insertions(+), 5 deletions(-)") == (12, 5)
    assert parse_shortstat(" 1 file changed, 7 insertions(+)") == (7, 0)
    assert parse_shortstat(" 2 files changed, 4 deletions(-)") == (0, 4)
    assert parse_shortstat("garbage") == (0, 0)


def test_parse_git_log_single_commit():
    """Tests that a single commit is parsed with correct sha, author, date, LOC, and merge status."""
    raw = _mk_output(
        (
            "abc123",
            "Alice",
            "alice@x.com",
            "2026-04-10T12:30:00+00:00",
            "parent1",
            "fix bug",
            "1 file changed, 10 insertions(+), 2 deletions(-)",
        ),
    )
    commits = parse_git_log(raw, "myrepo")
    assert len(commits) == 1
    c = commits[0]
    assert c.sha == "abc123"
    assert c.author_name == "Alice"
    assert c.author_email == "alice@x.com"
    assert c.committed_at == date(2026, 4, 10)
    assert c.insertions == 10
    assert c.deletions == 2
    assert c.is_merge is False
    assert c.loc == 12
    assert c.net_loc == 8


def test_parse_git_log_detects_merge_by_multiple_parents():
    """Tests that commits with multiple parents are flagged as merge commits."""
    raw = _mk_output(
        (
            "deadbee",
            "Bob",
            "bob@x.com",
            "2026-04-09T09:00:00+00:00",
            "p1 p2",
            "Merge pull request #5",
            "",
        ),
    )
    commits = parse_git_log(raw, "r")
    assert len(commits) == 1
    assert commits[0].is_merge is True
    assert commits[0].insertions == 0


def test_parse_git_log_empty_returns_empty():
    """Tests that empty or whitespace-only git log output returns an empty list."""
    assert parse_git_log("", "r") == []
    assert parse_git_log("   \n\n", "r") == []


def test_build_git_log_cmd_respects_flags():
    """Tests that --all is included when all_branches=True and --until is set to end+1 day."""
    cmd = _build_git_log_cmd("/tmp/r", date(2026, 4, 5), date(2026, 4, 11), all_branches=True)
    assert cmd[:4] == ["git", "-C", "/tmp/r", "log"]
    assert "--all" in cmd
    assert any(a.startswith("--since=2026-04-05") for a in cmd)
    # --until pushed to the day after `end`
    assert any(a.startswith("--until=2026-04-12") for a in cmd)

    cmd_main = _build_git_log_cmd("/tmp/r", date(2026, 4, 5), date(2026, 4, 11), all_branches=False)
    assert "--all" not in cmd_main
