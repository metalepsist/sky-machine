"""For comparison only: the lodge some modern tools read off the Moon's angle at the moment of birth.

It is not the birth lodge (本命宿), and nothing else in this package uses it.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from ..angles import norm360
from ..ephemeris import body_longitude, is_precise, julian_day
from ..inputs import BirthData, local_datetime, to_utc
from ..zodiac import SIGNS
from .data import LODGES, lodge_dict

#: Birth times are often rounded or remembered; another lodge within this many minutes is named.
CLOSE_MINUTES = 15
_FIRST = [han for han, _, _ in LODGES].index("婁")

ABOUT = {
    "status": "for reference only. This is not the birth lodge (本命宿): that is birth_lodge, from the "
    "lunar date",
    "use": "to explain why another site shows another lodge. Do not read a character from it, do not blend "
    "it with birth_lodge, and do not use it for compatibility",
    "rule": "the Moon's tropical longitude at the moment of birth, in 27 equal parts of 13°20′, with 婁 "
    "beginning at 0° Aries; no ox lodge 牛",
    "origin": "the Xiuyao jing (宿曜經) divides the twelve signs among the lodges in this order, but finds a "
    "person's lodge from the lunar date. Laying its signs on the tropical zodiac is a modern choice",
    "not_the_nakshatra": "the Indian nakshatra counts from the sidereal zodiac, so it is another thing again",
}


def lodge_at(longitude: float) -> int:
    """Index in :data:`LODGES` for a tropical longitude in degrees."""
    return (_FIRST + int(norm360(longitude) * 27 / 360)) % 27


def _lodge_of_moon(jd: float) -> int:
    return lodge_at(body_longitude("Moon", jd))


def _why_not(data: BirthData, jd: float, info: dict[str, Any]) -> str | None:
    if not data.get("time_known", True) or data.get("hour") is None:
        return (
            "the birth time is not known. The Moon crosses about one lodge a day, so the date alone does not "
            "settle it; noon is not used in its place"
        )
    if "tz_used" not in info and data.get("utc_offset") is None:
        return "the time zone of the birthplace is not known, so neither is the moment of birth; pass tz"
    if not is_precise(jd):
        return "outside 1600-2200 the Moon's position is not exact enough"
    return None


def _second_reading(data: BirthData, info: dict[str, Any]) -> float | None:
    """The other moment meant by a clock time at which the clocks changed (JD), if there is one."""
    if "tz_used" not in info:
        return None
    local = local_datetime(data).replace(tzinfo=ZoneInfo(info["tz_used"]))
    second = local.replace(fold=1)
    if second.utcoffset() == local.utcoffset():
        return None
    return julian_day(second.astimezone(timezone.utc).replace(tzinfo=None))


def _others(utc: datetime, lodge: int, second: float | None) -> list[dict[str, Any]]:
    """Other lodges that a small error in the birth time, or a change of the clocks, would give."""
    out = []
    for sign, word in ((-1, "earlier"), (1, "later")):
        jds = [julian_day(utc + timedelta(minutes=sign * m)) for m in range(CLOSE_MINUTES + 1)]
        if (other := _lodge_of_moon(jds[-1])) != lodge:
            minutes = next(m for m, jd in enumerate(jds) if _lodge_of_moon(jd) != lodge)
            unit = "minute" if minutes == 1 else "minutes"
            out.append({"birth": f"{minutes} {unit} {word}", "other_lodge": lodge_dict(other)})
    if second is not None and (other := _lodge_of_moon(second)) != lodge:
        birth = "the same clock time, read with the offset from after the change of the clocks"
        out.append({"birth": birth, "other_lodge": lodge_dict(other)})
    return out


def moon_angle_reference(data: BirthData) -> dict[str, Any]:
    """The reference entry: always says what it is, and gives a lodge only if the moment of birth is known."""
    utc, info = to_utc(data)
    jd = julian_day(utc)
    if reason := _why_not(data, jd, info):
        return {**ABOUT, "reference_lodge": None, "why_no_lodge": reason}
    longitude = body_longitude("Moon", jd)
    lodge = lodge_at(longitude)
    return {
        **ABOUT,
        "reference_lodge": lodge_dict(lodge),
        # cut off, not rounded: 29.999° is still in its sign
        "moon_tropical": {"sign": SIGNS[int(longitude // 30)], "deg": int(longitude % 30 * 100) / 100},
        "if_birth_time_is_off": _others(utc, lodge, _second_reading(data, info)),
    }
