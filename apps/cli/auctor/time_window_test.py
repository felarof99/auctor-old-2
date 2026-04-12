from datetime import date

import pytest

from auctor.time_window import TimeWindow, parse_window, previous_window


def test_parse_zero_day_is_today():
    w = parse_window("0d", today=date(2026, 4, 11))
    assert w.start == date(2026, 4, 11)
    assert w.end == date(2026, 4, 11)
    assert w.days == 1


def test_parse_seven_days_is_inclusive_week():
    w = parse_window("-7d", today=date(2026, 4, 11))
    assert w.start == date(2026, 4, 5)
    assert w.end == date(2026, 4, 11)
    assert w.days == 7


def test_parse_fourteen_days():
    w = parse_window("-14d", today=date(2026, 4, 11))
    assert w.start == date(2026, 3, 29)
    assert w.days == 14


def test_parse_invalid_raises():
    with pytest.raises(ValueError):
        parse_window("last week")
    with pytest.raises(ValueError):
        parse_window("")


def test_all_days_enumerates_window():
    w = TimeWindow(start=date(2026, 4, 9), end=date(2026, 4, 11))
    assert w.all_days() == [
        date(2026, 4, 9),
        date(2026, 4, 10),
        date(2026, 4, 11),
    ]


def test_previous_window_seven_days():
    w = TimeWindow(start=date(2026, 4, 5), end=date(2026, 4, 11))
    prev = previous_window(w)
    assert prev.days == 7
    assert prev.end == date(2026, 4, 4)
    assert prev.start == date(2026, 3, 29)
