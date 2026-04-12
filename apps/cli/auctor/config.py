"""Load the auctor YAML config."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_CONFIG_NAMES = ("auctor.yaml", "auctor.yml", ".auctor.yaml")
USER_CONFIG_DIR = Path.home() / ".auctor"


@dataclass
class Config:
    repos: list[str] = field(default_factory=list)
    exclude_authors: list[str] = field(default_factory=list)
    aliases: dict[str, str] = field(default_factory=dict)
    all_branches: bool = True

    def normalize_author(self, email: str, name: str) -> str:
        """Map an email or raw name to the canonical display name."""
        return self.aliases.get(email) or self.aliases.get(name) or name

    def is_excluded(self, author: str) -> bool:
        return author in self.exclude_authors


def find_config(cwd: Path | None = None) -> Path | None:
    """Search CWD, parents, then ~/.auctor/ for a config file."""
    cwd = cwd or Path.cwd()
    for parent in (cwd, *cwd.parents):
        for name in DEFAULT_CONFIG_NAMES:
            candidate = parent / name
            if candidate.is_file():
                return candidate
    for name in DEFAULT_CONFIG_NAMES:
        candidate = USER_CONFIG_DIR / name
        if candidate.is_file():
            return candidate
    return None


def load_config(path: Path | None = None) -> Config:
    if path is None:
        path = find_config()
    if path is None:
        raise FileNotFoundError(
            "No auctor config found. Create 'auctor.yaml' in the current "
            "directory (see auctor.yaml.example), or pass --config <path>."
        )
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")
    data = yaml.safe_load(path.read_text()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config at {path} must be a YAML mapping.")
    return Config(
        repos=[str(r) for r in (data.get("repos") or [])],
        exclude_authors=[str(a) for a in (data.get("exclude_authors") or [])],
        aliases={str(k): str(v) for k, v in (data.get("aliases") or {}).items()},
        all_branches=bool(data.get("all_branches", True)),
    )
