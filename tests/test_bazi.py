"""BaZi pillars near midnight, luck pillar starts and solar terms, against cases worked outside the engine.

Solar term times are those published by the Hong Kong Observatory (UTC+8): all 24 terms of 2015
(https://www.hko.gov.hk/en/gts/astron2015/Solar_Term_2015.htm) and the 中氣 of 2024 and 2026
(24 Solar Terms leaflets of the almanac). Equinoxes and solstices are from the US Naval Observatory (UT,
https://aa.usno.navy.mil/api/seasons). Pillars and luck starts were worked by hand from the rules in
``references/bazi.md``; the two births of 1945 and 1950 are examples from a Korean wiki article.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from itertools import pairwise
from typing import Any

import pytest

from sky_machine import calculate_full_profile, clock
from sky_machine.angles import norm180
from sky_machine.bazi.chart import bazi_chart, luck_start
from sky_machine.ephemeris import body_longitude, jd_to_datetime, julian_day
from sky_machine.inputs import InputError
from sky_machine.solar_terms import (
    SOLAR_TERMS,
    current_term,
    next_term,
    sun_longitude,
    term_error_minutes,
    warning_minutes,
    warning_reason,
)

HKT = timedelta(hours=8)
#: (longitude 285° first) month/day hour:minute of the 24 terms of 2015.
TERMS_2015 = (
    "01-06 00:21,01-20 17:43,02-04 11:58,02-19 07:50,03-06 05:56,03-21 06:45,04-05 10:39,04-20 17:42,"
    "05-06 03:53,05-21 16:45,06-06 07:58,06-22 00:38,07-07 18:12,07-23 11:30,08-08 04:01,08-23 18:37,"
    "09-08 07:00,09-23 16:21,10-08 22:43,10-24 01:47,11-08 01:59,11-22 23:25,12-07 18:53,12-22 12:48"
)
MAJOR_TERMS = {
    2024: "01-20 22:07,02-19 12:13,03-20 11:06,04-19 22:00,05-20 21:00,06-21 04:51,07-22 15:44,08-22 22:55,"
    "09-22 20:44,10-23 06:15,11-22 03:56,12-21 17:21",
    2026: "01-20 09:45,02-18 23:52,03-20 22:46,04-20 09:39,05-21 08:37,06-21 16:25,07-23 03:13,08-23 10:19,"
    "09-23 08:05,10-23 17:38,11-22 15:23,12-22 04:50",
}

#: March equinox, June solstice, September equinox, December solstice.
SEASONS = {
    1700: "03-20 14:26,06-21 13:52,09-23 02:28,12-21 17:37",
    1750: "03-20 17:11,06-21 15:44,09-23 04:49,12-21 20:50",
    1800: "03-20 20:12,06-21 17:52,09-23 07:26,12-22 00:16",
    1850: "03-20 23:02,06-21 19:59,09-23 10:00,12-22 03:37",
    1900: "03-21 01:39,06-21 21:40,09-23 12:20,12-22 06:41",
    1950: "03-21 04:35,06-21 23:36,09-23 14:43,12-22 10:13",
    2000: "03-20 07:35,06-21 01:48,09-22 17:28,12-21 13:37",
    2050: "03-20 10:19,06-21 03:33,09-22 19:28,12-21 16:38",
    2100: "03-20 13:05,06-21 05:33,09-22 22:02,12-21 19:52",
}


def _published() -> list[tuple[int, datetime]]:
    out = [
        ((22 + i) % 24, datetime.strptime(f"2015-{t}", "%Y-%m-%d %H:%M"))
        for i, t in enumerate(TERMS_2015.split(","))
    ]
    for year, times in MAJOR_TERMS.items():
        out += [
            ((23 + 2 * i) % 24, datetime.strptime(f"{year}-{t}", "%Y-%m-%d %H:%M"))
            for i, t in enumerate(times.split(","))
        ]
    return out


def _chart(local: str, offset: timedelta = HKT, **kwargs: Any) -> dict[str, Any]:
    at = datetime.strptime(local, "%Y-%m-%d %H:%M")
    return bazi_chart(julian_day(at - offset), at, **kwargs)


def _pillars(chart: dict[str, Any]) -> str:
    p = chart["four_pillars"]
    return " ".join(p[k]["stem"]["han"] + p[k]["branch"]["han"][0] for k in ("year", "month", "day", "hour"))


# ── solar terms ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize(("index", "local"), _published())
def test_terms_match_the_observatory(index: int, local: datetime) -> None:
    jd = julian_day(local - HKT)
    limit = 1 / 1440
    before, after = next_term(jd - 1), current_term(jd + 1)
    assert before.index == after.index == index
    assert before.jd == pytest.approx(after.jd, abs=1e-5)
    assert abs(before.jd - jd) < limit


@pytest.mark.parametrize("year", SEASONS)
def test_seasons_match_the_naval_observatory(year: int) -> None:
    for i, text in enumerate(SEASONS[year].split(",")):
        jd = julian_day(datetime.strptime(f"{year}-{text}", "%Y-%m-%d %H:%M"))
        term = next_term(jd - 1)
        assert term.index == 3 + 6 * i
        assert abs(term.jd - jd) * 1440 < term_error_minutes(jd)


def test_terms_use_the_sun_of_the_charts() -> None:
    for year in (1600, 1999, 2200):
        jd = julian_day(datetime(year, 6, 1))
        assert sun_longitude(jd) == body_longitude("Sun", jd)
        assert norm180(body_longitude("Sun", next_term(jd).jd) * 24) == pytest.approx(0, abs=1e-5)


@pytest.mark.parametrize(
    ("year", "minutes"), [(1599, 30), (1600, 2), (2100, 2), (2101, 5), (2200, 5), (2201, 30)]
)
def test_every_year_has_terms_and_states_their_error(year: int, minutes: int) -> None:
    first = julian_day(datetime(year, 1, 1))
    assert term_error_minutes(first) == minutes
    assert warning_minutes(first) == max(10, minutes)
    assert f"{minutes} minutes" in warning_reason(first)
    assert ("time given" in warning_reason(first)) is (minutes < 10)
    assert f"about {minutes} minutes" in luck_start(first + 40, date(year, 2, 10), True)["note"]
    terms = [current_term(first - 20)]  # across the border between the two formulas
    while terms[-1].jd < first + 370:
        terms.append(next_term(terms[-1].jd + 0.01))
    for a, b in pairwise(terms):
        assert b.index == (a.index + 1) % 24
        assert 14.5 < b.jd - a.jd < 16


def test_months_only_skips_the_middle_terms() -> None:
    jd = julian_day(datetime(2015, 2, 25))  # after Yu Shui, before Jing Zhe
    assert SOLAR_TERMS[current_term(jd).index][1] == "雨水"
    assert SOLAR_TERMS[current_term(jd, months_only=True).index][1] == "立春"
    assert SOLAR_TERMS[next_term(jd, months_only=True).index][1] == "驚蟄"


def test_months_change_at_the_published_times() -> None:
    branches = "丑寅卯辰巳午未申酉戌亥子"
    limit = timedelta(minutes=1)
    for i, text in enumerate(TERMS_2015.split(",")[::2]):
        at = datetime.strptime(f"2015-{text}", "%Y-%m-%d %H:%M")
        for moment, branch in ((at - limit, branches[i - 1]), (at + limit, branches[i])):
            assert _pillars(bazi_chart(julian_day(moment - HKT), moment)).split()[1][1] == branch


# ── births next to a change of month ─────────────────────────────────────────
@pytest.mark.parametrize(
    ("term", "year_changes"),
    [("2015-02-04 11:58", True), ("2015-03-06 05:56", False), ("2015-12-07 18:53", False)],
)
def test_warning_near_a_change_of_month(term: str, year_changes: bool) -> None:
    """The warning names the pillars that the chart on the other side of the 節 has."""
    at = datetime.strptime(term, "%Y-%m-%d %H:%M")
    before, after = (_chart(f"{at + timedelta(minutes=m):%Y-%m-%d %H:%M}") for m in (-8, 8))
    for chart, other, side in ((before, after, "before"), (after, before, "after")):
        (warning,) = chart["warnings"]
        year, month = _pillars(other).split()[:2]
        assert side in warning and f"month pillar may also be {month}" in warning
        assert (f"year pillar {year}" in warning) is year_changes
        assert "luck pillars" in warning and "good to about 2 minutes" in warning
    for m in (-12, 12):
        assert "warnings" not in _chart(f"{at + timedelta(minutes=m):%Y-%m-%d %H:%M}")


def test_no_warning_at_a_term_that_opens_no_month() -> None:
    assert "warnings" not in _chart("2015-06-22 00:38")  # Xia Zhi
    assert "warnings" not in _chart("2015-06-22 12:00", time_known=False)


def test_unknown_time_warns_on_the_whole_day_of_the_change() -> None:
    """Jing Zhe 2015 began at 05:56, six hours from the noon that stands for an unknown time."""
    (warning,) = _chart("2015-03-06 12:00", time_known=False)["warnings"]
    assert "begins on this day at 05:5" in warning and "month pillar may also be 戊寅" in warning
    assert "minutes" not in warning
    assert "warnings" not in _chart("2015-03-06 12:00")
    for day in ("2015-03-05", "2015-03-07"):
        assert "warnings" not in _chart(f"{day} 12:00", time_known=False)


def test_warning_reaches_the_profile() -> None:
    data = {"year": 2015, "month": 2, "day": 4, "tz": "Etc/GMT-8", "systems": ["bazi"]}
    (warning,) = calculate_full_profile(data)["charts"]["bazi"]["warnings"]
    assert "Li Chun" in warning and "time of day unknown" in warning


# ── births from 23:00 to 23:59 ───────────────────────────────────────────────
def test_late_zi_takes_the_hour_stem_of_the_next_day() -> None:
    """25 May 1990 is 庚寅 and the 26th 辛卯; the Zi hour of a 辛 day is 戊子 (丙辛從戊起)."""
    kst = timedelta(hours=9)
    assert _pillars(_chart("1990-05-25 22:59", kst)) == "庚午 辛巳 庚寅 丁亥"
    assert _pillars(_chart("1990-05-25 23:00", kst)) == "庚午 辛巳 庚寅 戊子"
    assert _pillars(_chart("1990-05-25 23:59", kst, late_zi="next_day")) == "庚午 辛巳 辛卯 戊子"
    for rule in ("same_day", "next_day"):
        assert _pillars(_chart("1990-05-26 00:30", kst, late_zi=rule)) == "庚午 辛巳 辛卯 戊子"
        assert _pillars(_chart("1990-05-25 00:30", kst, late_zi=rule)) == "庚午 辛巳 庚寅 丙子"


def test_late_zi_hour_stem_for_all_ten_day_stems() -> None:
    """五鼠遁 for the next day: 甲己→甲, 乙庚→丙, 丙辛→戊, 丁壬→庚, 戊癸→壬."""
    next_day = dict(zip("甲乙丙丁戊己庚辛壬癸", "丙戊庚壬甲丙戊庚壬甲", strict=True))
    seen = set()
    for day in range(1, 11):
        pillars = _pillars(_chart(f"2015-06-{day:02d} 23:30")).split()
        assert pillars[3] == next_day[pillars[2][0]] + "子"
        seen.add(pillars[2][0])
    assert len(seen) == 10


def test_late_zi_report() -> None:
    chart = _chart("1990-05-25 23:30", timedelta(hours=9))
    assert chart["late_zi"] == {"rule": "same_day", "applies": True, "other_day_pillar": "辛卯"}
    assert chart["day_master"]["han"] == "庚"
    other = _chart("1990-05-25 23:30", timedelta(hours=9), late_zi="next_day")
    assert other["late_zi"] == {"rule": "next_day", "applies": True, "other_day_pillar": "庚寅"}
    assert other["day_master"]["han"] == "辛"
    assert _chart("1990-05-25 12:00")["late_zi"]["applies"] is False


def test_late_zi_rule_is_checked() -> None:
    with pytest.raises(InputError, match="bazi_late_zi must be one of same_day, next_day"):
        _chart("1990-05-25 23:30", late_zi="midnight")


def test_late_zi_option_reaches_the_chart() -> None:
    data = {"year": 1990, "month": 5, "day": 25, "hour": 23, "tz": "Asia/Seoul", "systems": ["bazi"]}
    chart = calculate_full_profile({**data, "bazi_late_zi": "next_day"})["charts"]["bazi"]
    assert _pillars(chart) == "庚午 辛巳 辛卯 戊子"
    assert "bazi_late_zi" in calculate_full_profile({**data, "bazi_late_zi": "x"})["charts"]["bazi"]["error"]


# ── start of the luck pillars ────────────────────────────────────────────────
def _start(local: str, forward: bool) -> dict[str, Any]:
    at = datetime.strptime(local, "%Y-%m-%d %H:%M")
    return luck_start(julian_day(at - HKT), at.date(), forward)


@pytest.mark.parametrize(
    ("local", "forward", "term", "months", "start"),
    [
        # Li Chun was on 2015-02-04 at 11:58. Three days before it: 3 days = 1 year.
        ("2015-02-01 11:58", True, "立春", 12, date(2016, 2, 1)),
        # 8 days 6 hours after it: 8 days = 2 years 8 months, 6 hours = 1 month.
        ("2015-02-12 17:58", False, "立春", 33, date(2017, 11, 12)),
        # Jing Zhe on 2015-03-06 at 05:56, 21 days 11 hours 58 minutes later: 7 years, 59 days
        # 20 hours, to the day 60 days or 2 months of 30.
        ("2015-02-12 17:58", True, "驚蟄", 86, date(2022, 4, 12)),
    ],
)
def test_luck_start_by_hand(local: str, forward: bool, term: str, months: int, start: date) -> None:
    got = _start(local, forward)
    assert got["solar_term"]["han"] == term
    age = got["start_age"]
    # A minute of the solar term is two hours of age, so rounding can move the day.
    assert abs((age["years"] * 12 + age["months"]) * 30 + age["days"] - months * 30) <= 1
    assert abs((date.fromisoformat(got["start_date"]) - start).days) <= 1


def test_published_examples() -> None:
    chart = _chart("1950-06-25 04:00", timedelta(hours=9), gender="male")
    assert _pillars(chart) == "庚寅 壬午 辛卯 庚寅"
    assert chart["luck_start"]["start_age_rounded"] == 4
    first = chart["luck_pillars"][0]
    assert (first["stem"], first["branch"], first["direction"]) == ("Guǐ", "Goat", "forward")

    chart = _chart("1945-08-15 12:00", timedelta(hours=9), gender="male")
    assert _pillars(chart).startswith("乙酉 甲申")
    assert 7 <= chart["luck_start"]["days_to_term"] <= 8  # Li Qiu fell on 7 or 8 August
    pillars = [(p["stem"], p["branch"], p["direction"]) for p in chart["luck_pillars"][:2]]
    assert pillars == [("Guǐ", "Goat", "reverse"), ("Rén", "Horse", "reverse")]


def test_both_directions_span_one_month() -> None:
    for day in range(0, 365, 9):
        jd = julian_day(datetime(1987, 1, 1, 5)) + day
        birth = jd_to_datetime(jd).date()
        spans = [luck_start(jd, birth, forward)["days_to_term"] for forward in (True, False)]
        assert 29 < sum(spans) < 32


def test_luck_pillars_follow_the_start_date() -> None:
    with clock.frozen(datetime(2016, 1, 25)):
        chart = _chart("2015-02-01 11:58", gender="male")
        assert not any(p["is_current"] for p in chart["luck_pillars"])
    with clock.frozen(datetime(2026, 2, 10)):
        chart = _chart("2015-02-01 11:58", gender="male")
    assert [p["is_current"] for p in chart["luck_pillars"]] == [False, True] + [False] * 6
    second = chart["luck_pillars"][1]
    assert (second["age"][:2], second["approx_years"]) in (("11", "2026–2035"), ("10", "2026–2035"))


def test_direction_and_time_that_are_not_known() -> None:
    assert _chart("1990-05-25 12:00")["luck_start"]["direction_assumed"] is True
    assert _chart("1990-05-25 12:00", gender="f")["luck_start"]["direction_assumed"] is False
    assert "two months" in _chart("1990-05-25 12:00", time_known=False)["luck_start"]["note"]


def test_leap_day_start_stays_in_the_month() -> None:
    from sky_machine.bazi.chart import _add_months

    assert _add_months(date(2020, 2, 29), 12) == date(2021, 2, 28)
    assert _add_months(date(2020, 1, 31), 1) == date(2020, 2, 29)
    assert _add_months(date(2020, 12, 31), 2) == date(2021, 2, 28)
