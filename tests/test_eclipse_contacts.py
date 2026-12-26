"""Eclipses on a birth chart, against values found without the engine. The births are made up."""

from __future__ import annotations

import json
from datetime import datetime
from math import asin, atan2, cos, degrees, radians, sin
from typing import Any

import pytest

from sky_machine import SIGNS, calculate_full_profile, clock
from sky_machine.cli import main
from sky_machine.inputs import InputError
from sky_machine.western.native import Native

NYC = {"year": 1990, "month": 6, "day": 15, "hour": 14, "minute": 30, "lat": 40.7128, "lng": -74.006,
       "tz": "America/New_York"}  # fmt: skip
PERIOD = {"start_date": "2026-08-01", "end_date": "2027-08-31"}

#: JPL Horizons (DE441), geocentric apparent ecliptic longitude of date (quantity 31), retrieved 2026-12-26,
#: for NYC, 1990-06-15 18:30 UT.
NATAL = {
    "Sun": 84.3882124,
    "Moon": 348.9900552,
    "Mercury": 66.1571017,
    "Venus": 49.0961139,
    "Mars": 11.2359690,
    "Jupiter": 105.9481682,
    "Saturn": 294.0160107,
    "Uranus": 278.1546448,
    "Neptune": 283.7102787,
    "Pluto": 225.3960358,
}
#: The same quantity at the greatest eclipse in NASA's list: the Sun for a solar, the Moon for a lunar one.
ECLIPSES = {
    "2026-08-12 17:46": 140.0390720,
    "2026-08-28 04:13": 334.8528766,
    "2027-02-06 16:00": 317.6298302,
    "2027-02-20 23:13": 151.9842048,
    "2027-07-18 16:03": 295.9608979,
    "2027-08-02 10:07": 129.9185322,
    "2027-08-17 07:14": 324.0757363,
}
#: Local apparent sidereal time of that birth in degrees, US Naval Observatory
#: (aa.usno.navy.mil/api/siderealtime): 7h 09m 05.3943s.
SIDEREAL = (7 + 9 / 60 + 5.3943 / 3600) * 15
OBLIQUITY = 23.4406  # 23°26'21.4" in 2000, 0.47" a year more before it, and nutation
MAJOR = {0: "conjunction", 60: "sextile", 90: "square", 120: "trine", 180: "opposition"}


def _run(birth: dict[str, Any], **fields: Any) -> dict[str, Any]:
    result = calculate_full_profile({**birth, "mode": "eclipse_contacts", **fields})
    return result["eclipse_contacts"]  # type: ignore[no-any-return]


def _without_time(birth: dict[str, Any]) -> dict[str, Any]:
    return {**{k: v for k, v in birth.items() if k not in ("hour", "minute")}, "time_known": False}


def _altitude(lon: float) -> tuple[float, float]:
    """Altitude and hour angle of a point of the ecliptic at the birth of NYC."""
    eps, lat, lon = radians(OBLIQUITY), radians(NYC["lat"]), radians(lon)  # type: ignore[arg-type]
    declination = asin(sin(eps) * sin(lon))
    ascension = degrees(atan2(cos(eps) * sin(lon), cos(lon)))
    hour = radians((SIDEREAL - ascension + 180) % 360 - 180)
    height = asin(sin(lat) * sin(declination) + cos(lat) * cos(declination) * cos(hour))
    return degrees(height), degrees(hour)


def _angles() -> dict[str, float]:
    """The points of the ecliptic that are rising and culminating, found by trying them all."""
    lons = [i / 100 for i in range(36000)]
    rising = min((x for x in lons if _altitude(x)[1] < 0), key=lambda x: abs(_altitude(x)[0]))
    culminating = min(lons, key=lambda x: abs(_altitude(x)[1]))
    return {"Ascendant": rising, "Midheaven": culminating}


def _by_hand(lon: float, natal: dict[str, float], orb: float, aspects: dict[int, str]) -> dict[Any, float]:
    out = {}
    for point, there in natal.items():
        apart = abs(lon - there) % 360
        apart = min(apart, 360 - apart)
        for angle, name in aspects.items():
            if abs(apart - angle) <= orb:
                out[point, name] = abs(apart - angle)
    return out


# ── Against Horizons and sidereal time ──────────────────────────────────────
@pytest.mark.parametrize(("aspects", "orb"), [("hard", 3), ("major", 10), ("axis", 10)])
def test_contacts_and_houses_from_horizons_positions(aspects: str, orb: float) -> None:
    names = {"hard": (0, 90, 180), "axis": (0, 180), "major": tuple(MAJOR)}[aspects]
    natal = {**NATAL, **_angles()}
    rising = int(natal["Ascendant"] // 30)
    rows = _run(NYC, **PERIOD, contact_aspects=aspects, contact_orb=orb)["eclipses"]
    assert [r["greatest_utc"] for r in rows] == list(ECLIPSES)
    touched = set()
    for row in rows:
        lon = ECLIPSES[row["greatest_utc"]]
        expected = _by_hand(lon, natal, orb, {a: MAJOR[a] for a in names})
        found = {(c["point"], c["aspect"]): c["orb"] for c in row["contacts"]}
        assert set(found) == set(expected), row["greatest_utc"]
        for key, value in expected.items():
            assert found[key] == pytest.approx(value, abs=0.02), (row["greatest_utc"], key)
        assert list(found.values()) == sorted(found.values())
        assert row["contact"] == ("yes" if expected else "none")
        assert row["falls_at"]["sign"] == SIGNS[int(lon // 30)]
        assert row["falls_at"]["house"] == (int(lon // 30) - rising) % 12 + 1
        touched |= {point for point, _ in found}
    if aspects == "major":
        assert {"Ascendant", "Moon"} <= touched


def test_angles_from_sidereal_time() -> None:
    found = Native.from_data(dict(NYC))
    for ours, theirs in zip(found.angles(found.jd), _angles().values(), strict=True):
        assert ours == pytest.approx(theirs, abs=0.02)


def test_an_eclipse_that_touches_nothing_is_listed() -> None:
    result = _run(NYC, **PERIOD)
    assert result["count_by_contact"] == {"yes": 4, "possible": 0, "none": 3}
    free = [r for r in result["eclipses"] if r["contact"] == "none"]
    assert [r["greatest_utc"][:10] for r in free] == ["2027-02-20", "2027-08-02", "2027-08-17"]
    assert all(r["contacts"] == [] and r["falls_at"]["house"] for r in free)
    assert "not computed" in result["eclipse_note"]


def test_the_eclipses_are_those_of_the_eclipse_mode() -> None:
    fields = {**PERIOD, "kind": "lunar"}
    listed = calculate_full_profile({"mode": "eclipses", **fields})["eclipses"]
    found = _run(NYC, **fields)
    own = ("falls_at", "contact", "contacts")
    assert [{k: v for k, v in r.items() if k not in own} for r in found["eclipses"]] == listed["eclipses"]
    with clock.frozen(datetime(2026, 11, 25, 9, 30)):
        assert _run(NYC)["range"] == {"start_date": "2026-11-25", "end_date": "2027-11-25"}


# ── Around 0° Aries, and at the edge of the orb ─────────────────────────────
def test_across_0_aries() -> None:
    """The solar eclipse of 2034-03-20 is at 29.9° Pisces. This made-up birth has the Sun at 1° Aries."""
    birth = {**NYC, "year": 1991, "month": 3, "day": 22, "hour": 12}
    row = _run(birth, start_date="2034-03-01", end_date="2034-03-31")["eclipses"][0]
    assert row["falls_at"]["sign"] == "Pisces" and row["falls_at"]["deg"] > 29.5
    sun = next(c for c in row["contacts"] if c["point"] == "Sun")
    assert sun["aspect"] == "conjunction" and 1 < sun["orb"] < 2


def test_orb_is_the_limit() -> None:
    def points(orb: float) -> set[str]:
        rows = _run(NYC, start_date="2026-08-12", end_date="2026-08-12", contact_orb=orb)["eclipses"]
        return {c["point"] for r in rows for c in r["contacts"]}

    # Venus 49.0961 to 140.0391 - 90 = 50.0391: 0.943
    assert points(0.93) == set() and points(0.95) == {"Venus"}


# ── Birth time ──────────────────────────────────────────────────────────────
def test_without_a_birth_time() -> None:
    result = _run(_without_time(NYC), start_date="2026-01-01", end_date="2035-12-31", contact_orb=5)
    assert {x["what"] for x in result["left_out"]} == {"Ascendant and Midheaven", "houses"}
    assert "birth time is not known" in result["warnings"][0]
    assert result["count_by_contact"]["possible"] > 0
    timed = {
        hour: _run({**NYC, "hour": hour, "minute": 0}, **result["range"], contact_orb=5)["eclipses"]
        for hour in range(0, 24, 3)
    }
    moons = 0
    for i, row in enumerate(result["eclipses"]):
        assert "house" not in row["falls_at"]
        ranges = {(c["point"], c["aspect"]): c for c in row["contacts"]}
        assert not {"Ascendant", "Midheaven"} & {point for point, _ in ranges}
        moons += any(point == "Moon" and not c["certain"] for (point, _), c in ranges.items())
        for rows in timed.values():
            there = {(c["point"], c["aspect"]): c["orb"] for c in rows[i]["contacts"]}
            for key, orb in there.items():  # every contact of any hour is announced
                if key[0] not in ("Ascendant", "Midheaven"):
                    assert ranges[key]["orb"]["least"] - 0.01 <= orb <= ranges[key]["orb"]["greatest"] + 0.01
            assert {k for k, c in ranges.items() if c["certain"]} <= set(there)
        assert row["contact"] == (
            "yes" if any(c["certain"] for c in ranges.values()) else "possible" if ranges else "none"
        )
    assert moons > 0


def test_hour_left_out_is_not_noon() -> None:
    no_hour = {k: v for k, v in NYC.items() if k not in ("hour", "minute")}
    assert _run(no_hour, **PERIOD) == _run(_without_time(NYC), **PERIOD)


def test_without_a_birthplace() -> None:
    no_place = {k: v for k, v in NYC.items() if k not in ("lat", "lng")}
    result = _run(no_place, **PERIOD)
    assert result["left_out"] and "birthplace" in result["warnings"][0]
    assert result["eclipses"][0]["contacts"][0] == {"point": "Venus", "aspect": "square", "orb": 0.94}
    assert "house" not in result["eclipses"][0]["falls_at"]


def test_ascendant_at_the_edge_of_a_sign() -> None:
    """The first minute at which another sign rises: a minute earlier every house has another number."""

    def houses(minutes: int) -> tuple[list[int], dict[str, Any]]:
        birth = {**NYC, "hour": minutes // 60, "minute": minutes % 60}
        result = _run(birth, **PERIOD)
        return [r["falls_at"]["house"] for r in result["eclipses"]], result

    first = houses(14 * 60)[0]
    change = next(m for m in range(14 * 60, 18 * 60) if houses(m)[0] != first)
    now, result = houses(change)
    other = result["if_birth_time_is_off"][0]
    assert other["birth"] == "1 minute earlier"
    assert list(other["houses"].values()) == first == [h % 12 + 1 for h in now]
    assert any("edge of a sign" in w for w in result["warnings"])
    assert "if_birth_time_is_off" not in _run(NYC, **PERIOD)


def test_contacts_with_angles_carry_a_warning() -> None:
    result = _run(NYC, start_date="2020-01-01", end_date="2035-12-31")
    rows = [c for r in result["eclipses"] for c in r["contacts"]]
    angles = [c for c in rows if c["point"] in ("Ascendant", "Midheaven")]
    assert angles and all(0.1 < c["degrees_per_minute_of_birth_time"] < 0.5 for c in angles)
    assert any("only as good as the birth time" in w for w in result["warnings"])
    assert all("degrees_per_minute_of_birth_time" not in c for c in rows if c["point"] == "Saturn")


# ── Input and output ────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"start_date": "1980-01-01"}, "before the birth"),
        ({"start_date": "2150-01-01", "end_date": "2201-01-01"}, "years 1600 to 2200"),
        ({"year": 1599, "start_date": "1700-01-01"}, "births from 1600 to 2200"),
        ({"year": 2201, "start_date": "2200-01-01"}, "births from 1600 to 2200"),
        ({"start_date": "2000-01-01", "end_date": "2110-01-01"}, "limit for eclipses is 100 years"),
        ({"kind": "stellar"}, "kind must be one of all, solar, lunar"),
        ({"contact_aspects": "soft"}, "must be one of hard, axis, major"),
        ({"contact_orb": 0}, "above 0 and at most 10"),
        ({"contact_orb": 11}, "above 0 and at most 10"),
        ({"contact_orb": "nan"}, "above 0 and at most 10"),
        ({"contact_orb": "wide"}, "above 0 and at most 10"),
    ],
)
def test_errors_say_what_to_change(fields: dict[str, Any], message: str) -> None:
    with pytest.raises(InputError, match=message):
        _run({**NYC, **fields})


def test_edges_of_the_years() -> None:
    assert _run({**NYC, "year": 1600}, start_date="1601-01-01", end_date="1601-12-31")["count"] >= 4
    assert _run(NYC, start_date="2200-01-01", end_date="2200-12-31")["count"] >= 4


def test_rules_and_unread_fields() -> None:
    rules = _run(NYC, **PERIOD, contact_aspects="AXIS", contact_orb="1.5")["rules"]
    assert (rules["contact_aspects"], rules["contact_orb"]) == ("axis", 1.5)
    assert rules["aspects"] == ["conjunction", "opposition"]
    result = calculate_full_profile({**NYC, "mode": "eclipse_contacts", "orb": 1})
    assert result["ignored_fields"] == ["orb"]


def test_command_line_mcp_and_rest(
    capsys: pytest.CaptureFixture[str], mcp_module: Any, rest_app: Any
) -> None:
    from fastapi.testclient import TestClient

    expected = _run(NYC, **PERIOD)
    assert main(["--json", json.dumps({**NYC, **PERIOD, "mode": "eclipse_contacts"})]) == 0
    assert json.loads(capsys.readouterr().out)["eclipse_contacts"] == expected
    assert json.loads(mcp_module.get_eclipse_contacts(**NYC, **PERIOD))["eclipse_contacts"] == expected
    client = TestClient(rest_app)
    for path in ("/chart/eclipse-contacts", "/chart"):
        body = {**NYC, **PERIOD, "mode": "eclipse_contacts"}
        assert client.post(path, json=body).json()["eclipse_contacts"] == expected
    asked = {"messages": [{"role": "user", "content": "이번 일식은 어때?"}], "profile": NYC}
    assert "eclipse_contacts" in client.post("/interact", json=asked).text
