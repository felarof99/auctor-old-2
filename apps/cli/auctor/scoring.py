"""Work-score rubric: LOC size × complexity, normalized to 0.0–1.0."""
from __future__ import annotations

import re

LOC_BUCKETS: list[tuple[int, str, int]] = [
    (10, "small", 1),
    (50, "medium", 3),
    (200, "large", 5),
]
LOC_XLARGE_SCORE = 9

COMPLEXITY_SCORES: dict[str, int] = {
    "low": 1,
    "medium": 5,
    "high": 7,
    "critical": 9,
}

MAX_SCORE = 9 * 9  # 81


def loc_bucket(loc: int) -> tuple[str, int]:
    """Classify total lines touched into a size bucket with a score."""
    for threshold, label, score in LOC_BUCKETS:
        if loc <= threshold:
            return label, score
    return "xlarge", LOC_XLARGE_SCORE


_PREFIX_RE = re.compile(r"^(\w+)[(:!]")

PREFIX_COMPLEXITY: dict[str, str] = {
    "feat": "high",
    "feature": "high",
    "refactor": "high",
    "perf": "high",
    "fix": "medium",
    "build": "medium",
    "ci": "low",
    "docs": "low",
    "style": "low",
    "test": "low",
    "chore": "low",
    "revert": "medium",
}


WORK_TYPES = ("feature", "bug", "ktlo")

PREFIX_WORK_TYPE: dict[str, str] = {
    "feat": "feature",
    "feature": "feature",
    "refactor": "feature",
    "perf": "feature",
    "fix": "bug",
    "bugfix": "bug",
    "hotfix": "bug",
    "revert": "bug",
    "docs": "ktlo",
    "style": "ktlo",
    "test": "ktlo",
    "chore": "ktlo",
    "ci": "ktlo",
    "build": "ktlo",
}


def classify_work_type(subject: str) -> str:
    """Classify a commit subject into Feature / Bug / KTLO."""
    m = _PREFIX_RE.match(subject.strip().lower())
    if m:
        prefix = m.group(1)
        if prefix in PREFIX_WORK_TYPE:
            return PREFIX_WORK_TYPE[prefix]
    return "feature"


def classify_complexity(subject: str) -> str:
    """Infer complexity from a conventional-commit subject line."""
    m = _PREFIX_RE.match(subject.strip().lower())
    if m:
        prefix = m.group(1)
        if prefix in PREFIX_COMPLEXITY:
            return PREFIX_COMPLEXITY[prefix]
    return "medium"


def work_score(loc: int, complexity: str = "medium") -> float:
    """Compute a normalized work score (0.0 – 1.0).

    score = loc_score × complexity_score / MAX_SCORE
    """
    _, ls = loc_bucket(loc)
    cs = COMPLEXITY_SCORES.get(complexity, COMPLEXITY_SCORES["medium"])
    return (ls * cs) / MAX_SCORE
