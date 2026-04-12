"""Work-score rubric: LOC size × complexity, normalized to 0.0–1.0."""
from __future__ import annotations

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


def work_score(loc: int, complexity: str = "medium") -> float:
    """Compute a normalized work score (0.0 – 1.0).

    score = loc_score × complexity_score / MAX_SCORE
    """
    _, ls = loc_bucket(loc)
    cs = COMPLEXITY_SCORES.get(complexity, COMPLEXITY_SCORES["medium"])
    return (ls * cs) / MAX_SCORE
