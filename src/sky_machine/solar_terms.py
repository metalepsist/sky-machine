"""The 24 solar terms (節氣): names, the term in force and the instants at which terms begin.

A term begins when the Sun's apparent longitude reaches a multiple of 15°. From 1600 to 2200 that is the
Sun of the charts and the date search. In other years a simpler formula for the geometric longitude is
used, to which aberration and the main nutation term are added here.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .angles import norm180, sind
from .ephemeris import _SCHLYTER_EPOCH, _sun, body_longitude, is_precise, julian_day

#: ``(pinyin, han, Korean)``. Li Chun (Sun at 315°) comes first; even indexes are the twelve 節 that open
#: the months of the stem-branch calendar, odd indexes the twelve 中氣.
SOLAR_TERMS: list[tuple[str, str, str]] = [
    ("Li Chun", "立春", "입춘"),
    ("Yu Shui", "雨水", "우수"),
    ("Jing Zhe", "驚蟄", "경칩"),
    ("Chun Fen", "春分", "춘분"),
    ("Qing Ming", "清明", "청명"),
    ("Gu Yu", "穀雨", "곡우"),
    ("Li Xia", "立夏", "입하"),
    ("Xiao Man", "小滿", "소만"),
    ("Mang Zhong", "芒種", "망종"),
    ("Xia Zhi", "夏至", "하지"),
    ("Xiao Shu", "小暑", "소서"),
    ("Da Shu", "大暑", "대서"),
    ("Li Qiu", "立秋", "입추"),
    ("Chu Shu", "處暑", "처서"),
    ("Bai Lu", "白露", "백로"),
    ("Qiu Fen", "秋分", "추분"),
    ("Han Lu", "寒露", "한로"),
    ("Shuang Jiang", "霜降", "상강"),
    ("Li Dong", "立冬", "입동"),
    ("Xiao Xue", "小雪", "소설"),
    ("Da Xue", "大雪", "대설"),
    ("Dong Zhi", "冬至", "동지"),
    ("Xiao Han", "小寒", "소한"),
    ("Da Han", "大寒", "대한"),
]
LI_CHUN_LON = 315.0
#: Allowance for the time given, not for the calculation: a birth time on record, the clock at the moment of
#: a question or the hour noted for a building can each be some minutes off.
TIME_MARGIN_MINUTES = 10
_YEAR_2101 = julian_day(datetime(2101, 1, 1))
_DEGREES_PER_DAY = 360 / 365.2422


def sun_longitude(jd: float) -> float:
    """Apparent longitude of the Sun in degrees (not reduced to 0-360) at ``jd`` (UT)."""
    if is_precise(jd):
        return body_longitude("Sun", jd)
    d = jd - _SCHLYTER_EPOCH
    sun = _sun(d)
    aberration = -0.00569 / sun["r"]
    nutation = -0.00478 * sind(125.12 - 0.0529538 * d)
    return sun["lon"] + aberration + nutation


def term_error_minutes(jd: float) -> int:
    """How far the beginning of a term around ``jd`` can be from the time in an almanac.

    Up to 2100 the published times are met to the minute, give or take the rounding. After that the
    rotation of the Earth, and so the clock, cannot be foretold any better. The simpler formula was
    measured against JPL Horizons for 1500-1599 and 2201-2600; before 1500 it is further off.
    """
    if not is_precise(jd):
        return 30
    return 2 if jd < _YEAR_2101 else 5


def warning_minutes(jd: float) -> int:
    """How close to a term a moment has to be for a warning that it may lie on the other side.

    The wider of :data:`TIME_MARGIN_MINUTES` and the error of the term itself.
    """
    return max(TIME_MARGIN_MINUTES, term_error_minutes(jd))


def warning_reason(jd: float) -> str:
    """Why the warning starts at :func:`warning_minutes`; true of a birth, a question and a building alike."""
    error = term_error_minutes(jd)
    if error > TIME_MARGIN_MINUTES:
        return f"in these years the calculated term can be {error} minutes off, or more before 1500"
    return (
        f"the calculated term is good to about {error} minutes, but the time given may itself be "
        f"some minutes off, so this warning starts at {TIME_MARGIN_MINUTES}"
    )


@dataclass(frozen=True)
class SolarTerm:
    """A term and the instant (JD, UT) at which it begins."""

    index: int
    jd: float

    def names(self) -> dict[str, str]:
        name, han, ko = SOLAR_TERMS[self.index]
        return {"name": name, "han": han, "ko": ko}


def term_index(jd: float) -> int:
    """Index in :data:`SOLAR_TERMS` of the term in force."""
    return int((sun_longitude(jd) - LI_CHUN_LON) % 360 // 15)


def _begins(index: int, near: float) -> SolarTerm:
    """The beginning of term ``index`` closest to ``near``."""
    jd = near
    for _ in range(8):
        step = norm180(LI_CHUN_LON + 15 * index - sun_longitude(jd)) / _DEGREES_PER_DAY
        jd += step
        if abs(step) < 1e-7:
            break
    return SolarTerm(index, jd)


def current_term(jd: float, months_only: bool = False) -> SolarTerm:
    """The term in force at ``jd``; with ``months_only``, the 節 that opened the current month."""
    index = term_index(jd)
    if months_only:
        index -= index % 2
    return _begins(index, jd)


def next_term(jd: float, months_only: bool = False) -> SolarTerm:
    """The first term (or 節) to begin after ``jd``."""
    index = term_index(jd) + 1
    if months_only:
        index += index % 2
    return _begins(index % 24, jd)


def solar_year(jd: float, local: datetime) -> int:
    """The year counted from Li Chun: ``local.year``, or the one before in January and early February."""
    before = local.month in (1, 2) and sun_longitude(jd) % 360 < LI_CHUN_LON
    return local.year - before
