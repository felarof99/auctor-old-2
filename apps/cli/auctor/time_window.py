"""Parse relative time windows like '-7d', '-14d', '0d'.

Semantics:
    0d    -> today only                    (1 day)
    -7d   -> last 7 days ending today      ([today - 6, today], 7 days)
    -14d  -> last 14 days ending today     ([today - 13, today], 14 days)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

_WINDOW_RE = re.compile(r"^-?(\d+)d$")


@dataclass(frozen=True)
class TimeWindow:
    start: date
    end: date

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def all_days(self) -> list[date]:
        return [self.start + timedelta(days=i) for i in range(self.days)]

    def __str__(self) -> str:
        return f"{self.start.isoformat()} → {self.end.isoformat()} ({self.days}d)"


def previous_window(window: TimeWindow) -> TimeWindow:
    """Return the window of equal length immediately before `window`."""
    delta = timedelta(days=window.days)
    return TimeWindow(start=window.start - delta, end=window.start - timedelta(days=1))


def parse_window(arg: str, today: date | None = None) -> TimeWindow:
    """Parse '0d' / '-7d' / '-14d' into a TimeWindow ending today."""
    today = today or date.today()
    if arg is None:
        raise ValueError("Window cannot be None.")
    m = _WINDOW_RE.match(arg.strip())
    if not m:
        raise ValueError(
            f"Invalid window '{arg}'. Expected e.g. '0d', '-7d', '-14d'."
        )
    n = int(m.group(1))
    if n <= 1:
        return TimeWindow(start=today, end=today)
    start = today - timedelta(days=n - 1)
    return TimeWindow(start=start, end=today)
