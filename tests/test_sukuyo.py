"""Sukuyo: the Japanese old calendar, the birth lodge, what is open about it, and two people."""

import math
from datetime import date, timedelta
from typing import Any

import pytest

from sky_machine import calculate_full_profile
from sky_machine.inputs import InputError
from sky_machine.sky.positions import moon, sun, tt_to_ut
from sky_machine.sukuyo.calendar import FIRST_DAY, LAST_DAY, MONTHS, japanese_lunar_date, other_lunar_date
from sky_machine.sukuyo.chart import lodge_number
from sky_machine.sukuyo.data import FIRST_DAY_LODGES, LODGES, SEAT_ORDER, TEMPERAMENTS
from sky_machine.sukuyo.lunar_table import MONTH_LABELS, MONTH_LENGTHS, OTHER_STARTS
from sky_machine.sukuyo.relationships import compare, distance, relation, seat
from sky_machine.ziwei.calendar import MONTHS as KOREAN_MONTHS

HAN = [han for han, _, _ in LODGES]
JST, TOKYO_MEAN_TIME = 9.0, 9 + 19 / 60 + 1 / 3600


def born(day: str, tz: str | None = "Asia/Tokyo", time: str | None = None, **extra: Any) -> dict[str, Any]:
    y, m, d = map(int, day.split("-"))
    data: dict[str, Any] = {"year": y, "month": m, "day": d, **extra}
    if tz:
        data["tz"] = tz
    if time:
        data["hour"], data["minute"] = map(int, time.split(":"))
    return data


def sukuyo(*args: Any, **extra: Any) -> dict[str, Any]:
    result = calculate_full_profile({**born(*args, **extra), "mode": "sukuyo"})["sukuyo"]
    assert isinstance(result, dict)
    return result


def lodge(*args: Any, **extra: Any) -> str:
    return str(sukuyo(*args, **extra)["birth_lodge"]["han"])


def open_points(*args: Any, **extra: Any) -> dict[str, str | None]:
    return {w["rule"]: w.get("other_lodge", {}).get("han") for w in sukuyo(*args, **extra)["warnings"]}


# ── calendar ──
def _instants() -> tuple[list[float], list[tuple[int, float]]]:
    """New moons, and the Sun's entries into multiples of 30°, from 1872 to 2101 (Julian days, UT)."""

    def solve(jd: float, angle: Any, speed: float) -> float:
        for _ in range(12):
            step = ((angle(jd) + 180) % 360 - 180) / speed
            jd -= step
            if abs(step) < 1e-7:
                break
        return tt_to_ut(jd)

    def elongation(jd: float) -> float:
        return moon(jd)[0] - sun(jd)[0]

    new_moons = [solve(2451550.09766 + 29.530588861 * k, elongation, 12.19) for k in range(-1590, 1260)]
    terms = [
        (i % 12, solve(2451623.8 + 30.43685 * i, lambda jd, i=i: sun(jd)[0] - 30 * i, 0.9856))
        for i in range(-1545, 1225)
    ]
    return new_moons, terms


def _tenpo_months(new_moons: list[float], terms: list[tuple[int, float]], offset: float) -> dict[date, str]:
    """First day → label of each month, by the rules in the docstring of the table."""

    def day(jd: float) -> date:
        return date.fromordinal(math.floor(jd + 0.5 + offset / 24) - 1721425)

    starts = [day(jd) for jd in new_moons]
    entries: list[list[int]] = [[] for _ in starts]
    k = 0
    for sign, jd in terms:
        while k + 1 < len(starts) and starts[k + 1] <= day(jd):
            k += 1
        entries[k].append(sign)
    fixed = [
        (k, {0: 2, 3: 5, 6: 8, 9: 11}[s]) for k, signs in enumerate(entries) for s in signs if s % 3 == 0
    ]
    labels: dict[date, str] = {}
    for (a, number), (b, following) in zip(fixed, fixed[1:], strict=False):
        between = range(a + 1, b)
        if len(between) == 1:  # 2033: the winter solstice goes first, and the months before it follow
            assert (starts[a].year, number, following) == (2033, 8, 11)
            for back, label in enumerate("kjih"):
                labels[starts[b - back]] = label
            continue
        labels.setdefault(starts[a], chr(96 + number))
        leap = next((k for k in between if not entries[k]), None) if len(between) == 3 else None
        for k in between:
            if k == leap:
                labels[starts[k]] = chr(64 + number)
            else:
                number = number % 12 + 1
                labels[starts[k]] = chr(96 + number)
    return labels


def test_the_table_follows_from_the_sky() -> None:
    new_moons, terms = _instants()
    jst = _tenpo_months(new_moons, terms, JST)
    tokyo = _tenpo_months(new_moons, terms, TOKYO_MEAN_TIME)
    change = date(1888, 1, 1)
    expected = {d: m for d, m in tokyo.items() if d < change} | {d: m for d, m in jst.items() if d >= change}
    expected = {d: m for d, m in expected.items() if FIRST_DAY <= d <= LAST_DAY}
    table = {m.start: label for m, label in zip(MONTHS, MONTH_LABELS, strict=True)}
    assert table == dict(sorted(expected.items()))
    # Tokyo mean time and Japan Standard Time part ways in one month only
    early = {d for d in tokyo if FIRST_DAY <= d < change} ^ {d for d in jst if FIRST_DAY <= d < change}
    assert early == {date(1884, 4, 25), date(1884, 4, 26)}


def test_table_is_whole() -> None:
    assert len(MONTH_LENGTHS) == len(MONTH_LABELS) == len(MONTHS) == 2821
    assert (FIRST_DAY, LAST_DAY) == (date(1872, 12, 30), date(2101, 1, 28))
    assert {(m.month, m.leap) for m in MONTHS if not m.leap} == {(n, False) for n in range(1, 13)}
    for start, (other, _) in OTHER_STARTS.items():
        assert date.fromisoformat(start) in {m.start for m in MONTHS}
        assert abs(date.fromisoformat(other) - date.fromisoformat(start)) == timedelta(days=1)


#: New moons within 5 minutes of midnight, as given by the National Astronomical Observatory of Japan in Japan
#: Standard Time (eco.mtk.nao.ac.jp, 朔・弦・望 長期版): the day is the first of a month.
NAOJ_FIRST_DAYS = (
    *("1875-05-06", "1883-07-05", "1908-09-25", "1913-12-27", "1932-10-29", "1934-10-09", "1967-05-09"),
    *("2005-12-02", "2012-06-20", "2017-02-26", "2035-01-10", "2050-02-22", "2052-10-23", "2071-04-01"),
    *("2044-11-19", "2051-11-03", "2074-08-23", "2092-02-08", "2097-01-14"),
)


@pytest.mark.parametrize("day", NAOJ_FIRST_DAYS)
def test_first_days_of_the_observatory(day: str) -> None:
    assert japanese_lunar_date(date.fromisoformat(day)).day == 1


def test_same_months_as_in_korea_where_both_tables_reach() -> None:
    japanese = {(m.start, m.year, m.month, m.leap) for m in MONTHS}
    assert {(m.start, m.year, m.month, m.leap) for m in KOREAN_MONTHS} <= japanese


def test_outside_the_table_is_refused() -> None:
    assert lodge(FIRST_DAY.isoformat()) == "虚"  # day 1 of month 12
    assert sukuyo(LAST_DAY.isoformat())["lunar_date"]["year"] == 2100
    with pytest.raises(InputError, match="not calculated before 1872-12-30"):
        sukuyo("1872-12-29")
    with pytest.raises(InputError, match="not calculated after 2101-01-28"):
        sukuyo("2101-01-29")


# ── lodge ──
def test_tables() -> None:
    assert len(set(HAN)) == 27 and "牛" not in HAN
    assert FIRST_DAY_LODGES == "室奎胃畢参鬼張角氐心斗虚"
    assert sorted("".join(t[3] for t in TEMPERAMENTS)) == sorted(HAN)


def test_example_of_the_old_text() -> None:
    """Day 5 of month 2 is 畢 (Xiuyao jing, first scroll)."""
    assert HAN[lodge_number(2, 5)] == "畢"
    assert lodge("2024-03-14") == "畢"


def test_examples_of_a_korean_post() -> None:
    """Two examples of the lunar table in a personal post (DC Inside, 2024-03-11)."""
    assert HAN[lodge_number(1, 10)] == "井"
    found = sukuyo("1970-01-01", tz="Asia/Seoul", time="12:00")
    assert found["lunar_date"] == {"year": 1969, "month": 11, "day": 24, "leap_month": False}
    assert found["birth_lodge"]["han"] == "房"


#: Invented birthdays, checked against senjutsu.jp and ba-zi.ai (the first is outside their years).
@pytest.mark.parametrize(
    ("day", "lunar", "expected"),
    [
        ("1880-01-01", (1879, 11, 20, False), "軫"),
        ("1905-01-20", (1904, 12, 15, False), "星"),  # after the solar, before the lunar new year
        ("1928-04-04", (1928, 2, 14, True), "軫"),
        ("1945-02-12", (1944, 12, 30, False), "室"),  # last day of a year
        ("1945-02-13", (1945, 1, 1, False), "室"),
        ("1986-10-19", (1986, 9, 16, False), "畢"),
        ("2005-12-01", (2005, 10, 30, False), "箕"),
        ("2005-12-02", (2005, 11, 1, False), "斗"),  # new moon at 00:01 in Japan, a day earlier in China
        ("2012-05-01", (2012, 3, 11, True), "翼"),  # month 4 in China
        ("1984-11-23", (1984, 10, 1, True), "心"),
        ("1964-02-12", (1963, 12, 29, False), "危"),
        ("2023-04-10", (2023, 2, 20, True), "尾"),
        ("2033-12-25", (2033, 11, 4, True), "危"),
    ],
)
def test_birth_lodges(day: str, lunar: tuple[int, int, int, bool], expected: str) -> None:
    result = sukuyo(day)
    assert tuple(result["lunar_date"].values()) == lunar
    assert result["birth_lodge"]["han"] == expected


def test_the_birth_time_does_not_change_the_lodge() -> None:
    assert {lodge("1990-05-07", time=t) for t in (None, "00:00", "12:00", "23:59")} == {lodge("1990-05-07")}


# ── what is open ──
def test_plain_birth_has_no_warnings() -> None:
    assert open_points("1990-05-07") == {}
    assert open_points("1990-05-07", "Asia/Seoul") == {}
    assert open_points("1990-05-07", None) == {"birthplace": None}


def test_leap_month_names_the_other_count() -> None:
    assert open_points("2012-05-01") == {"leap_month": "角"}


def test_birth_abroad() -> None:
    evening, morning = born("1990-06-15", "America/New_York", "20:00"), "05:00"
    assert open_points("1990-06-15", "America/New_York", "20:00") == {"birthplace": "胃"}
    assert open_points("1990-06-15", "America/New_York", morning) == {}
    assert open_points("1990-06-15", "America/New_York") == {"birthplace": "胃"}
    assert lodge("1990-06-15", "America/New_York", "20:00") == lodge("1990-06-15") == "婁"
    assert (
        "already 1990-06-16"
        in calculate_full_profile({**evening, "mode": "sukuyo"})["sukuyo"]["warnings"][0]["message"]
    )
    assert open_points("1990-06-15", "Pacific/Auckland", "01:00") == {"birthplace": "奎"}
    # an offset or a longitude places a birth as well
    assert open_points("1990-06-15", None, "20:00", utc_offset=-4) == {"birthplace": "胃"}
    assert open_points("1990-06-15", None, "20:00", lng=-74.0) == {"birthplace": "胃"}


def test_no_warning_if_the_other_date_has_the_same_lodge() -> None:
    """The last day of a month of 30 days and the first of the next can share a lodge."""
    assert lodge("2024-02-09") == lodge("2024-02-10") == "室"
    assert open_points("2024-02-09", "America/New_York", "20:00") == {}


def test_summer_time_in_japan_keeps_the_date() -> None:
    assert open_points("1949-07-01", "Asia/Tokyo", "00:30") == {}


def test_midnight() -> None:
    assert open_points("1990-05-07", time="23:50") == {"midnight": lodge("1990-05-08")}
    assert open_points("1990-05-07", time="00:09") == {"midnight": lodge("1990-05-06")}
    assert open_points("1990-05-07", time="23:49") == open_points("1990-05-07", time="00:10") == {}


@pytest.mark.parametrize(
    ("day", "reason", "other"),
    [
        ("2033-08-24", None, None),
        ("2033-08-25", "leap_month_2033", (2033, 7, 1, True)),
        ("2033-10-23", "leap_month_2033", (2033, 9, 1, False)),
        ("2033-12-22", "leap_month_2033", (2033, 12, 1, False)),
        ("2034-02-18", "leap_month_2033", (2034, 1, 30, False)),
        ("2034-02-19", None, None),
        ("1884-04-24", None, None),
        ("1884-04-25", "tokyo_time", (1884, 4, 1, False)),
        ("1884-04-26", "tokyo_time", (1884, 4, 2, False)),
        ("2051-11-02", None, None),
        ("2051-11-03", "future_new_moon", (2051, 9, 30, False)),
        ("2051-11-04", "future_new_moon", (2051, 10, 1, False)),
        ("2074-08-22", "future_new_moon", (2074, 7, 1, False)),
        ("2074-09-21", None, None),
    ],
)
def test_where_the_calendar_is_open(
    day: str, reason: str | None, other: tuple[int, int, int, bool] | None
) -> None:
    found = other_lunar_date(date.fromisoformat(day))
    assert (found and found[0]) == reason
    assert (found and tuple(found[1].as_dict().values())) == other


def test_open_dates_are_real_dates() -> None:
    day, seen = FIRST_DAY, 0
    while day <= LAST_DAY:
        if found := other_lunar_date(day):
            seen += 1
            assert 1 <= found[1].day <= 30 and found[1] != japanese_lunar_date(day)
        day += timedelta(days=1)
    assert 300 < seen < 330


# ── two people ──
def test_all_pairs() -> None:
    names = {
        "命": "命",
        "業": "業胎",
        "胎": "業胎",
        **dict.fromkeys("栄親", "栄親"),
        **dict.fromkeys("友衰", "友衰"),
    }
    names |= {**dict.fromkeys("安壊", "安壊"), **dict.fromkeys("危成", "危成")}
    opposite = dict(zip("命業胎栄親友衰安壊危成", "命胎業親栄衰友壊安成危", strict=True))
    for a in range(27):
        for b in range(27):
            mine, theirs = seat(a, b), seat(b, a)
            assert theirs["han"] == opposite[mine["han"]]
            assert relation(a, b) == relation(b, a)
            assert relation(a, b)["han"] == names[mine["han"]]
            assert distance(a, b) == distance(b, a)
            steps = distance(a, b)["steps"]
            band = distance(a, b)["band"]
            assert steps == min(abs(a - b), 27 - abs(a - b))
            assert (band and band["name"]) == (
                None if steps in (0, 9) else "near" if steps < 5 else "middle" if steps < 9 else "far"
            )
            assert mine["classic_verdict"] == ("good" if mine["han"] in "栄安成友親" else "bad")
            both = {mine["classic_verdict"], theirs["classic_verdict"]}
            assert (both == {"good"}) == (names[mine["han"]] == "栄親")


def test_seats_of_the_old_text() -> None:
    """The text spells out the seats for a person of 畢."""
    rows = {"命": "畢", "業": "軫", "胎": "女"}
    listed = "畢觜参井鬼柳星張翼" + "軫角亢氐房心尾箕斗" + "女虚危室壁奎婁胃昴"
    own = HAN.index("畢")
    assert [HAN[(own + i) % 27] for i in range(27)] == list(listed)
    assert all(SEAT_ORDER[listed.index(han)] == name for name, han in rows.items())


#: Rows of the 27×27 table of stellica.jp: own lodge, seat → the lodges near, middle and far.
@pytest.mark.parametrize(
    ("own", "name", "near", "middle", "far"),
    [
        ("角", "栄", "亢", "参", "危"),
        ("角", "安", "房", "鬼", "壁"),
        ("角", "壊", "張", "箕", "胃"),
        ("亢", "親", "角", "虚", "觜"),
        ("氐", "友", "角", "虚", "觜"),
    ],
)
def test_published_table(own: str, name: str, near: str, middle: str, far: str) -> None:
    for band, other in (("near", near), ("middle", middle), ("far", far)):
        found = compare(HAN.index(own), HAN.index(other))
        assert found["classic"]["personB_is_for_personA"]["han"] == name
        assert found["modern"]["distance"]["band"]["name"] == band


def test_compatibility_mode() -> None:
    pair = {**born("1990-05-07"), "mode": "sukuyo_compatibility"}
    result = calculate_full_profile({**pair, "partner": born("1988-06-21")})["sukuyo_compatibility"]
    assert "score" not in result and result["rules"]["score"].startswith("none")
    assert result["if_a_lodge_is_the_other_one"] == []
    a, b = (HAN.index(result["people"][p]["birth_lodge"]["han"]) for p in ("personA", "personB"))
    assert {k: result[k] for k in ("classic", "modern")} == compare(a, b)
    leap = calculate_full_profile({**pair, "partner": born("2012-05-01")})["sukuyo_compatibility"]
    (other,) = leap["if_a_lodge_is_the_other_one"]
    assert other["personB_lodge"]["han"] == "角"
    with pytest.raises(InputError, match="partner"):
        calculate_full_profile(dict(pair))


def test_in_systems_and_beside_other_modes() -> None:
    natal = calculate_full_profile({**born("1990-05-07"), "systems": ["sukuyo"]})
    assert natal["charts"]["sukuyo"]["birth_lodge"]["han"] == lodge("1990-05-07")
    assert "sukuyo" not in calculate_full_profile(born("1990-05-07"))["charts"]


def test_unread_fields_are_named() -> None:
    result = calculate_full_profile({**born("1990-05-07"), "mode": "sukuyo", "target_year": 2027})
    assert result["ignored_fields"] == ["target_year"]
    assert result["input_warning"].endswith("It has no fields besides the birth data")
