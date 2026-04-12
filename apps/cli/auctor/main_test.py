from pathlib import Path

from auctor import main as main_module


def test_split_window_default_when_none_given():
    """Tests that split_window returns -7d default when no window token is provided."""
    window, rest = main_module.split_window([])
    assert window == "-7d"
    assert rest == []


def test_split_window_extracts_window_token():
    """Tests that split_window extracts the window token regardless of position in argv."""
    window, rest = main_module.split_window(["-14d", "--no-chart"])
    assert window == "-14d"
    assert rest == ["--no-chart"]

    window, rest = main_module.split_window(["--no-chart", "0d"])
    assert window == "0d"
    assert rest == ["--no-chart"]


def test_split_window_strips_leading_subcommand():
    """Tests that 'repo' and 'report' leading tokens are silently stripped from argv."""
    assert main_module.split_window(["repo", "-7d"]) == ("-7d", [])
    assert main_module.split_window(["report", "-14d", "--no-chart"]) == (
        "-14d",
        ["--no-chart"],
    )


def test_run_errors_on_missing_config(tmp_path: Path, capsys):
    """Tests that run() returns exit code 2 and prints an error when config file is missing."""
    rc = main_module.run(["-7d", "-c", str(tmp_path / "missing.yaml"), "--no-chart"])
    assert rc == 2
    assert "error" in capsys.readouterr().err.lower()


def test_run_errors_on_empty_repos(tmp_path: Path, capsys):
    """Tests that run() returns exit code 2 when config has an empty repos list."""
    cfg = tmp_path / "auctor.yaml"
    cfg.write_text("repos: []\n")
    rc = main_module.run(["-7d", "-c", str(cfg), "--no-chart"])
    assert rc == 2
    assert "no repos" in capsys.readouterr().err.lower()
