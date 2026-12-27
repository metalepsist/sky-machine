"""Japanese old calendar: table lookup from 1872-12-30 on, and the other date where the calendar is open."""

from __future__ import annotations

from bisect import bisect_right
from datetime import date, timedelta

from ..inputs import InputError
from ..ziwei.calendar import LunarDate, read_table
from .lunar_table import (
    MONTH_LABELS,
    MONTH_LENGTHS,
    OTHER_NUMBERS_2033,
    OTHER_STARTS,
    START,
    START_YEAR,
)

MONTHS = read_table(START, START_YEAR, MONTH_LABELS, MONTH_LENGTHS)
_STARTS = [m.start for m in MONTHS]
FIRST_DAY = MONTHS[0].start
LAST_DAY = MONTHS[-1].start + timedelta(days=MONTHS[-1].length - 1)


def japanese_lunar_date(day: date) -> LunarDate:
    """The date in the Japanese old calendar of a Gregorian day (``InputError`` outside the table)."""
    if day < FIRST_DAY:
        raise InputError(
            f"sukuyo is not calculated before {FIRST_DAY}: until then Japan had an official lunar calendar, "
            f"which has to be looked up and cannot be derived from the sky; got {day}"
        )
    if day > LAST_DAY:
        raise InputError(
            f"sukuyo is not calculated after {LAST_DAY}, the end of the calendar table; got {day}"
        )
    m = MONTHS[bisect_right(_STARTS, day) - 1]
    return LunarDate(m.year, m.month, (day - m.start).days + 1, m.leap)


def other_lunar_date(day: date) -> tuple[str, LunarDate] | None:
    """The reason why the calendar is open on ``day``, and the date by the other reading; else None."""
    lunar = japanese_lunar_date(day)
    start = day - timedelta(days=lunar.day - 1)
    if number := OTHER_NUMBERS_2033.get(start.isoformat()):
        year = lunar.year + (number < lunar.month and lunar.month == 12)
        return "leap_month_2033", LunarDate(year, number, lunar.day, start.isoformat() == "2033-08-25")
    for ours, (theirs, reason) in OTHER_STARTS.items():
        here, there = date.fromisoformat(ours), date.fromisoformat(theirs)
        month = MONTHS[bisect_right(_STARTS, here) - 1]
        if min(here, there) <= day < here + timedelta(days=month.length):
            if day >= there:
                return reason, LunarDate(month.year, month.month, (day - there).days + 1, month.leap)
            before = MONTHS[bisect_right(_STARTS, here) - 2]
            return reason, LunarDate(before.year, before.month, before.length + 1, before.leap)
    return None
