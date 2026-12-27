"""The lodge of the Moon's angle: a reference beside the birth lodge, never in its place."""

from datetime import datetime, timedelta
from typing import Any

import pytest

from sky_machine import calculate_full_profile
from sky_machine.ephemeris import body_longitude, julian_day
from sky_machine.inputs import InputError
from sky_machine.sukuyo.data import LODGES
from sky_machine.sukuyo.moon_angle import CLOSE_MINUTES, lodge_at, moon_angle_reference

HAN = [han for han, _, _ in LODGES]
#: The twelve signs from Aries on, as the first scroll of the Xiuyao jing fills them (Chinese Wikisource):
#: each lodge has four feet (足), and each sign nine.
SIGNS_OF_THE_TEXT = (
    *("婁4胃4昴1", "昴3畢4觜2", "觜2参4井3", "井1鬼4柳4", "星4張4翼1", "翼3軫4角2"),
    *("角2亢4氐3", "氐1房4心4", "尾4箕4斗1", "斗3女4虚2", "虚2危4室3", "室1壁4奎4"),
)
ORDER = "婁胃昴畢觜参井鬼柳星張翼軫角亢氐房心尾箕斗女虚危室壁奎"


def born(moment: str, tz: str | None = "Asia/Tokyo", **extra: Any) -> dict[str, Any]:
    t = datetime.fromisoformat(moment)
    data = {"year": t.year, "month": t.month, "day": t.day, "hour": t.hour, "minute": t.minute, **extra}
    return {**data, "tz": tz} if tz else data


def sukuyo(data: dict[str, Any]) -> dict[str, Any]:
    result = calculate_full_profile({**data, "mode": "sukuyo"})["sukuyo"]
    assert isinstance(result, dict)
    return result


def both(data: dict[str, Any]) -> tuple[str, str | None]:
    """``(birth lodge, reference lodge)``"""
    found = sukuyo(data)
    lodge = found["moon_angle_reference"]["reference_lodge"]
    return found["birth_lodge"]["han"], lodge and lodge["han"]


def others(data: dict[str, Any]) -> list[tuple[str, str]]:
    rows = moon_angle_reference(data)["if_birth_time_is_off"]
    return [(row["birth"], row["other_lodge"]["han"]) for row in rows]


# ── the rule ──
def test_the_layout_of_the_old_text() -> None:
    """A foot is 30° / 9 = 3°20′. The middle of every foot lies in the lodge that the text gives it to."""
    feet = "".join(
        han * int(n) for sign in SIGNS_OF_THE_TEXT for han, n in zip(sign[::2], sign[1::2], strict=True)
    )
    assert len(feet) == 108 and all(sum(map(int, sign[1::2])) == 9 for sign in SIGNS_OF_THE_TEXT)
    assert [HAN[lodge_at((i + 0.5) * 360 / 108)] for i in range(108)] == list(feet)


@pytest.mark.parametrize("i", range(27))
def test_edges(i: int) -> None:
    edge = i * 360 / 27
    assert HAN[lodge_at(edge + 1e-9)] == ORDER[i]
    assert HAN[lodge_at(edge - 1e-9)] == ORDER[i - 1]


def test_the_circle_closes() -> None:
    assert [HAN[lodge_at(x)] for x in (0, 360, -1e-20, 359.999999, 360.000001)] == list("婁婁婁奎婁")
    assert "牛" not in {HAN[lodge_at(x / 10)] for x in range(3600)}


# ── births ──
@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (born("1970-01-01 12:00", "Asia/Seoul"), ("房", "亢")),  # a personal post, DC Inside, 2024-03-11
        (born("1991-12-03 21:00"), ("心", "房")),  # an answer on Yahoo Chiebukuro, 2010
        # invented births, as nakshatra.tokyo/01/suku1.html gave them in December 2026
        (born("2010-07-02 19:40"), ("壁", "壁")),
        (born("2010-07-02 20:10"), ("壁", "奎")),
        (born("1986-03-26 02:49"), ("氐", "角")),
        (born("1935-01-18 04:23"), ("柳", "鬼")),
        (born("2002-12-08 03:39"), ("室", "虚")),
        (born("1955-08-08 21:02", None, utc_offset=9), ("婁", "婁")),
    ],
)
def test_published_births(data: dict[str, Any], expected: tuple[str, str]) -> None:
    assert both(data) == expected


def test_every_edge_in_the_sky() -> None:
    """Follow the Moon once round: a minute before and after each edge, each side names the other."""

    def lodge(t: datetime) -> int:
        return lodge_at(body_longitude("Moon", julian_day(t)))

    def at(t: datetime) -> dict[str, Any]:
        return born(t.isoformat(" "), "UTC")

    t, seen = datetime(2024, 1, 1), []
    while len(seen) < 27:
        after = t + timedelta(hours=12)
        if lodge(t) != lodge(after):
            low, high = 0, 720  # minutes after t
            while high - low > 1:
                middle = (low + high) // 2
                low, high = (
                    (middle, high) if lodge(t + timedelta(minutes=middle)) == lodge(t) else (low, middle)
                )
            last, first = t + timedelta(minutes=low), t + timedelta(minutes=high)
            old, new = HAN[lodge(last)], HAN[lodge(first)]
            assert ORDER.index(new) == (ORDER.index(old) + 1) % 27
            assert both(at(last))[1] == old and both(at(first))[1] == new
            assert others(at(last)) == [("1 minute later", new)]
            assert others(at(first)) == [("1 minute earlier", old)]
            wide, narrow = timedelta(minutes=CLOSE_MINUTES), timedelta(minutes=CLOSE_MINUTES - 1)
            assert others(at(first - wide)) == [(f"{CLOSE_MINUTES} minutes later", new)]
            assert others(at(last - wide)) == others(at(first + wide)) == []
            assert others(at(first + narrow)) == [(f"{CLOSE_MINUTES} minutes earlier", old)]
            seen.append(new)
        t = after
    assert sorted(seen) == sorted(HAN)


# ── no lodge without the moment of birth ──
@pytest.mark.parametrize(
    ("data", "reason"),
    [
        ({"year": 1990, "month": 5, "day": 7, "tz": "Asia/Seoul"}, "birth time"),
        (born("1990-05-07 12:00", time_known=False), "birth time"),
        (born("1990-05-07 12:00", None), "time zone"),
        (born("1990-05-07 12:00", None, lng=127.0), "time zone"),  # an estimate is not a time zone
        (born("1990-05-07 12:00", "Asia/Nowhere"), "time zone"),
    ],
)
def test_what_is_missing_is_named(data: dict[str, Any], reason: str) -> None:
    found = sukuyo(data)
    reference = found["moon_angle_reference"]
    assert reference["reference_lodge"] is None and reason in reference["why_no_lodge"]
    assert not {"moon_tropical", "if_birth_time_is_off"} & set(reference)
    assert found["birth_lodge"]["han"] == both(born("1990-05-07 12:00"))[0]


def test_midnight_is_a_time() -> None:
    assert both(born("1990-05-07 00:00"))[1] is not None


# ── the clock ──
def test_the_time_zone_counts() -> None:
    assert both(born("2010-07-02 20:10"))[1] == both(born("2010-07-02 11:10", "UTC"))[1] == "奎"
    assert both(born("2010-07-02 20:10", "Europe/Paris"))[1] == "奎"
    assert both(born("2010-07-02 20:10", "Asia/Kolkata"))[1] == "奎"
    assert both(born("2010-07-02 20:10", "Australia/Sydney"))[1] == "壁"


def test_summer_time_counts() -> None:
    """Seoul had UTC+10 in the summer of 1988, so the Moon was an hour less far on than by today's clock."""
    summer = moon_angle_reference(born("1988-07-01 12:00", "Asia/Seoul"))
    assert summer == moon_angle_reference(born("1988-07-01 12:00", None, utc_offset=10))
    assert summer != moon_angle_reference(born("1988-07-01 12:00", None, utc_offset=9))


def test_an_hour_that_came_twice() -> None:
    """New York set its clocks back on 1980-10-26; between the two 01:30s the Moon went from 觜 to 参."""
    data = born("1980-10-26 01:30", "America/New_York")
    assert both(data)[1] == "觜"
    assert ("the same clock time, read with the offset from after the change of the clocks", "参") in others(
        data
    )
    assert [both(born("1980-10-26 01:30", None, utc_offset=h))[1] for h in (-4, -5)] == ["觜", "参"]


# ── years ──
def test_years_without_an_exact_moon() -> None:
    for year in (1500, 1599, 2201):
        found = moon_angle_reference(born(f"{year}-05-07 12:00", "UTC"))
        assert found["reference_lodge"] is None and "1600-2200" in found["why_no_lodge"]
    for year in (1600, 2200):
        assert moon_angle_reference(born(f"{year}-05-07 12:00", "UTC"))["reference_lodge"]
    with pytest.raises(InputError, match="1872-12-30"):  # the lunar calendar ends sooner than that
        sukuyo(born("1599-05-07 12:00"))


# ── apart from everything else ──
def test_it_says_what_it_is() -> None:
    for data in (born("1991-12-03 21:00"), {"year": 1991, "month": 12, "day": 3}):
        reference = sukuyo(data)["moon_angle_reference"]
        assert "reference only" in reference["status"] and "not the birth lodge" in reference["status"]
        assert "compatibility" in reference["use"] and "sidereal" in reference["not_the_nakshatra"]
        assert "birth_lodge" not in reference


def test_the_birth_lodge_does_not_follow_it() -> None:
    early, late = (sukuyo(born(f"2010-07-02 {t}")) for t in ("19:40", "20:10"))
    assert early.pop("moon_angle_reference") != late.pop("moon_angle_reference")
    assert early == late


def test_compatibility_leaves_it_out() -> None:
    pair = {"mode": "sukuyo_compatibility", "partner": born("1970-01-01 12:00", "Asia/Seoul")}
    timed = calculate_full_profile({**born("2010-07-02 19:40"), **pair})["sukuyo_compatibility"]
    assert timed == calculate_full_profile({**born("2010-07-02 20:10"), **pair})["sukuyo_compatibility"]
    assert "moon_angle" not in str(timed) and "reference_lodge" not in str(timed)


def test_beside_a_natal_chart() -> None:
    natal = calculate_full_profile({**born("1991-12-03 21:00"), "systems": ["sukuyo"]})
    assert natal["charts"]["sukuyo"]["moon_angle_reference"]["reference_lodge"]["han"] == "房"
