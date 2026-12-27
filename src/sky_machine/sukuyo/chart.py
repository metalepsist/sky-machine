"""The birth lodge (本命宿): one lodge for the day of birth, taken from a table and not from the Moon."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from ..inputs import BirthData, InputError, checked_datetime, local_datetime, to_utc
from ..ziwei.calendar import LunarDate
from .calendar import FIRST_DAY, LAST_DAY, japanese_lunar_date, other_lunar_date
from .data import FIRST_DAY_LODGES, LODGES, SUKUYO_SYSTEM, TEMPERAMENTS, lodge_dict
from .moon_angle import moon_angle_reference

FIELDS: tuple[str, ...] = ()

_HAN = [han for han, _, _ in LODGES]
_JAPAN = timedelta(hours=9)
#: A birth this close to midnight may have been noted on the wrong side of it.
MIDNIGHT_MINUTES = 10

RULES = {
    "lodges": "27, without the ox lodge 牛",
    "birth_lodge": "each lunar month begins with a fixed lodge, and each day moves on by one lodge",
    "lunar_calendar": "Japanese old calendar: Tenpo rules with the true Sun and Moon in Japan Standard Time "
    f"(Tokyo mean time before 1888), {FIRST_DAY} to {LAST_DAY}",
    "leap_month": "same table as the month before it",
    "leap_month_2033": "leap month 11, as the Japanese calendar association recommends",
    "date": "the calendar date where the person was born, from midnight to midnight. A convention of this "
    "engine: no rule for births outside Japan was found",
    "birth_time": "not needed and not used for the lodge",
    "not_the_moon": "the lodge is a calendar symbol, not the place of the Moon in the sky. For the real Moon "
    "use the nakshatra of the Vedic chart, and do not mix the two",
}

_OPEN_CALENDAR = {
    "leap_month_2033": "the rules of the old calendar do not settle the months from 2033-08-25 to "
    "2034-02-18; with another leap month",
    "tokyo_time": "the new moon that opens this month fell after midnight in the Tokyo time then in use, but "
    "just before midnight on 1884-04-25 in Japan Standard Time; if the month begins there",
    "future_new_moon": "the new moon that opens this month falls within 2 minutes of midnight, closer than "
    "clock time can be foretold that far ahead; if it falls on the other day",
}


def lodge_number(month: int, day: int) -> int:
    """Index in :data:`LODGES` for a lunar month and day. A leap month has the number of the month before."""
    return (_HAN.index(FIRST_DAY_LODGES[month - 1]) + day - 1) % 27


def lodge_of(lunar: LunarDate) -> int:
    return lodge_number(lunar.month, lunar.day)


def temperament(number: int) -> dict[str, str]:
    han, ko, meaning, _ = next(t for t in TEMPERAMENTS if _HAN[number] in t[3])
    return {"han": han, "ko": ko, "meaning": meaning}


@dataclass(frozen=True)
class SukuyoBirth:
    """``day`` is the local date. ``japan_days`` are the dates it can have been in Japan at that moment,
    or None when neither a time zone nor a longitude says where the birth took place."""

    day: date
    japan_days: tuple[date, ...] | None
    other_side_of_midnight: date | None = None
    time_known: bool = False

    @classmethod
    def from_data(cls, data: BirthData) -> SukuyoBirth:
        day = checked_datetime(data["year"], data["month"], data["day"]).date()
        known = bool(data.get("time_known", True)) and data.get("hour") is not None
        other = None
        if known:
            local = local_datetime(data)
            minutes = local.hour * 60 + local.minute
            if minutes < MIDNIGHT_MINUTES:
                other = day - timedelta(days=1)
            elif minutes >= 1440 - MIDNIGHT_MINUTES:
                other = day + timedelta(days=1)
        clock_times = [{}] if known else [{"hour": 0, "minute": 0}, {"hour": 23, "minute": 59}]
        moments = [to_utc({**data, "time_known": True, **t}) for t in clock_times]
        placed = (
            "tz_used" in moments[0][1] or data.get("utc_offset") is not None or data.get("lng") is not None
        )
        if data.get("tz") in ("Asia/Tokyo", "Japan"):  # Japan's own clock, also in the summer time of 1948-51
            japan_days: tuple[date, ...] | None = (day,)
        elif placed:
            japan_days = tuple(sorted({(utc + _JAPAN).date() for utc, _ in moments}))
        else:
            japan_days = None
        return cls(day, japan_days, other, known)

    @property
    def lunar(self) -> LunarDate:
        return japanese_lunar_date(self.day)

    @property
    def lodge(self) -> int:
        return lodge_of(self.lunar)

    def warnings(self) -> list[dict[str, Any]]:
        """What could give this birth another lodge: each with its ``rule``, and ``other_lodge`` if known."""
        out: list[dict[str, Any]] = []

        def add(rule: str, message: str, lodge: int) -> None:
            if lodge != self.lodge:
                out.append({"rule": rule, "message": message, "other_lodge": lodge_dict(lodge)})

        lunar = self.lunar
        if lunar.leap:
            add(
                "leap_month",
                "born in a leap month: it is counted here like the month before it, as Japanese sites do; "
                "counted like the month after it, the lodge is another",
                lodge_number(lunar.month % 12 + 1, lunar.day),
            )
        if found := other_lunar_date(self.day):
            reason, other = found
            add(reason, f"{_OPEN_CALENDAR[reason]}, the lodge is another", lodge_of(other))
        if self.japan_days is None:
            out.append(
                {
                    "rule": "birthplace",
                    "message": "no time zone was given. Nothing changes for a birth in Japan; elsewhere the "
                    "date in Japan can have been another at that moment, and with it the lodge",
                }
            )
        for day in self.japan_days or ():
            if day == self.day:
                continue
            when = "it was" if self.time_known else "for part of that day it was"
            when += " already" if day > self.day else " still"
            try:
                lodge = lodge_of(japanese_lunar_date(day))
            except InputError:  # the day next to an end of the table
                continue
            add(
                "birthplace",
                f"the local date {self.day} is used; {when} {day} in Japan. Going by the date "
                "in Japan, the lodge is another. No source settles which date to take",
                lodge,
            )
        if self.other_side_of_midnight:
            try:
                add(
                    "midnight",
                    f"born within {MIDNIGHT_MINUTES} minutes of midnight: if the date is "
                    f"{self.other_side_of_midnight}, the lodge is another. Use the date on the birth record",
                    lodge_of(japanese_lunar_date(self.other_side_of_midnight)),
                )
            except InputError:
                pass
        return out

    def other_lodges(self) -> list[int]:
        """The lodges named in the warnings, each once."""
        han = [w["other_lodge"]["han"] for w in self.warnings() if "other_lodge" in w]
        return [_HAN.index(h) for h in dict.fromkeys(han)]


def person(birth: SukuyoBirth) -> dict[str, Any]:
    return {
        "date_used": birth.day.isoformat(),
        "lunar_date": birth.lunar.as_dict(),
        "birth_lodge": lodge_dict(birth.lodge),
        "warnings": birth.warnings(),
    }


def sukuyo_chart(data: BirthData) -> dict[str, Any]:
    """Birth lodge with the rules applied, the lunar date, the classic temperament and what is open.

    ``moon_angle_reference`` stands apart from all of it, see :mod:`.moon_angle`.
    """
    birth = SukuyoBirth.from_data(data)
    found = person(birth)
    warnings = found.pop("warnings")
    return {
        "system": SUKUYO_SYSTEM,
        "rules": dict(RULES),
        **found,
        "classic_temperament": {
            **temperament(birth.lodge),
            "source": "Xiuyao jing (宿曜經), first scroll: one of seven groups of lodges",
        },
        "warnings": warnings,
        "moon_angle_reference": moon_angle_reference(data),
    }
