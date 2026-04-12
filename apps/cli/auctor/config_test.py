import textwrap
from pathlib import Path

import pytest

from auctor.config import Config, find_config, load_config


def test_load_full_config(tmp_path: Path):
    """Tests that a complete YAML config loads repos, excludes, aliases, and all_branches correctly."""
    cfg_file = tmp_path / "auctor.yaml"
    cfg_file.write_text(textwrap.dedent("""\
        repos:
          - /tmp/repo-a
          - /tmp/repo-b
        exclude_authors:
          - dependabot[bot]
        aliases:
          alice@x.com: Alice
        all_branches: false
    """))
    cfg = load_config(cfg_file)
    assert cfg.repos == ["/tmp/repo-a", "/tmp/repo-b"]
    assert cfg.exclude_authors == ["dependabot[bot]"]
    assert cfg.aliases == {"alice@x.com": "Alice"}
    assert cfg.all_branches is False


def test_load_empty_file_gives_defaults(tmp_path: Path):
    """Tests that an empty YAML file produces a Config with default values."""
    cfg_file = tmp_path / "auctor.yaml"
    cfg_file.write_text("")
    cfg = load_config(cfg_file)
    assert cfg.repos == []
    assert cfg.exclude_authors == []
    assert cfg.all_branches is True


def test_load_missing_raises(tmp_path: Path):
    """Tests that loading a nonexistent config file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nope.yaml")


def test_find_config_walks_up(tmp_path: Path):
    """Tests that find_config walks parent directories to locate auctor.yaml."""
    (tmp_path / "auctor.yaml").write_text("repos: []\n")
    sub = tmp_path / "a" / "b"
    sub.mkdir(parents=True)
    found = find_config(sub)
    assert found == tmp_path / "auctor.yaml"


def test_normalize_author_prefers_email_then_name():
    """Tests that normalize_author matches email first, then name, then falls back to raw name."""
    cfg = Config(aliases={"alice@x.com": "Alice", "bobby": "Bob"})
    assert cfg.normalize_author("alice@x.com", "alice") == "Alice"
    assert cfg.normalize_author("unknown@x.com", "bobby") == "Bob"
    assert cfg.normalize_author("other@x.com", "carol") == "carol"
