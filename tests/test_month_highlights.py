"""The dates of a month, against stepping through it and against JPL Horizons. The births are made up."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from itertools import pairwise
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from sky_machine import calculate_full_profile, clock, julian_day
from sky_machine.angles import norm180
from sky_machine.cli import main
from sky_machine.inputs import InputError
from sky_machine.sky.positions import longitude, ut_to_tt
from sky_machine.western.eclipse_contacts import NatalPoints
from sky_machine.western.month_highlights import ORDER, _Collector, _Event, _Month
from sky_machine.western.native import Native

NYC = {"year": 1990, "month": 6, "day": 15, "hour": 14, "minute": 30, "lat": 40.7128, "lng": -74.006,
       "tz": "America/New_York"}  # fmt: skip
SYDNEY = {"year": 1985, "month": 11, "day": 3, "hour": 6, "minute": 45, "lat": -33.8688, "lng": 151.2093,
          "tz": "Australia/Sydney"}  # fmt: skip
SKY = json.loads((Path(__file__).parent / "sky_events.json").read_text())
PLANETS = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")
SLOW = PLANETS[3:]


def _run(birth: dict[str, Any], year: int, month: int, **fields: Any) -> dict[str, Any]:
    data = {**birth, "mode": "month_highlights", "target_year": year, "target_month": month, **fields}
    return calculate_full_profile(data)["month_highlights"]  # type: ignore[no-any-return]


def _events(birth: dict[str, Any], year: int, month: int, **fields: Any) -> tuple[_Month, list[_Event]]:
    """Every event of the month, chosen or not."""
    data = {**birth, "target_year": year, "target_month": month, **fields}
    native = Native.from_data(data)
    found = _Month(native, data)
    return found, _Collector(found, NatalPoints(native, data)).events()


def _without_time(birth: dict[str, Any]) -> dict[str, Any]:
    return {**{k: v for k, v in birth.items() if k not in ("hour", "minute")}, "time_known": False}


def _shown(result: dict[str, Any]) -> list[dict[str, Any]]:
    return [e for d in result["dates"] for e in (d["chosen_for"], *d["also_that_day"])]


# ── What is found ───────────────────────────────────────────────────────────
def _step_through(year: int, month: int, zone: str, natal: dict[str, float]) -> Counter[str]:
    """Count the events of a month from positions every three hours."""
    first = datetime(year, month, 1, tzinfo=ZoneInfo(zone)).astimezone(timezone.utc).replace(tzinfo=None)
    after = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=ZoneInfo(zone))
    last = after.astimezone(timezone.utc).replace(tzinfo=None)
    steps = round((last - first) / timedelta(hours=3))
    times = [ut_to_tt(julian_day(first + (last - first) * i / steps)) for i in range(steps + 1)]
    found: Counter[str] = Counter()
    lons = {b: [longitude(b, t) for t in times] for b in ("Sun", "Moon", *PLANETS)}
    phases = [(m - s) % 360 for m, s in zip(lons["Moon"], lons["Sun"], strict=True)]
    found["new"] = sum(a > 300 and b < 60 for a, b in pairwise(phases))
    found["full"] = sum(a < 180 <= b for a, b in pairwise(phases))
    for body in ("Sun", *PLANETS):
        found["sign_change"] += sum(a // 30 != b // 30 for a, b in pairwise(lons[body]))
        speeds = [norm180(longitude(body, t + 0.01) - longitude(body, t - 0.01)) > 0 for t in times]
        found["retrograde_start"] += sum(a and not b for a, b in pairwise(speeds))
        found["retrograde_end"] += sum(b and not a for a, b in pairwise(speeds))
    for body in PLANETS[2:]:
        for there in natal.values():
            for side in (0, 60, 90, 120, 180, 240, 270, 300):
                off = [norm180(x - there - side) for x in lons[body]]
                found["transit"] += sum((a < 0) != (b < 0) and abs(a) < 90 for a, b in pairwise(off))
    return found


@pytest.mark.parametrize(
    ("birth", "year", "month", "zone"),
    [
        (NYC, 2026, 8, "America/New_York"),
        (NYC, 2027, 2, "Asia/Seoul"),
        (NYC, 2024, 11, "Pacific/Kiritimati"),
        (SYDNEY, 2025, 3, "Australia/Sydney"),
        (SYDNEY, 2028, 12, "Pacific/Honolulu"),
    ],
)
def test_nothing_is_missed_or_added(birth: dict[str, Any], year: int, month: int, zone: str) -> None:
    native = Native.from_data(dict(birth))
    points = NatalPoints(native, dict(birth))
    expected = _step_through(year, month, zone, points.moments[0])
    result = _run(birth, year, month, reading_tz=zone)
    left_out = result.get("transits_left_out", {"count": 0})["count"]
    kinds = Counter(e["event"] for e in _shown(result))
    kinds.update(result["not_chosen"]["by_kind"])
    assert result["events_found"] == sum(kinds.values())
    assert kinds["new_moon"] + kinds["solar_eclipse"] == expected["new"]
    assert kinds["full_moon"] + kinds["lunar_eclipse"] == expected["full"]
    assert kinds["transit"] + left_out == expected["transit"]
    for kind in ("sign_change", "retrograde_start", "retrograde_end"):
        assert kinds[kind] == expected[kind], kind


@pytest.mark.parametrize("kind", ["ingress", "retrograde_start", "retrograde_end"])
def test_times_match_horizons(kind: str) -> None:
    birth = {**NYC, "year": 1601}
    minutes = {"Jupiter": 5, "Saturn": 20, "Uranus": 60, "Neptune": 60, "Pluto": 60}
    checked = 0
    for event in SKY["events"]:
        if event["kind"] != kind or event["planet"] == "Moon" or event["utc"] < "1701":
            continue
        at = datetime.fromisoformat(event["utc"])
        ours = "sign_change" if kind == "ingress" else kind
        month, events = _events(birth, at.year, at.month, reading_tz="UTC")
        near = [
            abs(month.utc(e.jd) - at)
            for e in events
            if e.kind == ours
            and e.details["planet"] == event["planet"]
            and (kind != "ingress" or e.details["enters"] == event["sign"])
        ]
        assert near and min(near) <= timedelta(minutes=minutes.get(event["planet"], 2)), event
        checked += 1
    assert checked >= 10


@pytest.mark.parametrize(
    ("month", "planet", "aspect", "natal", "utc", "lon", "speed"),
    [
        # longitude of the planet at that minute from JPL Horizons (quantity 31), retrieved 2026-12-26
        ((2026, 8), "Mars", "conjunction", 84.3882124, "2026-08-02 22:57", 84.3879629, 0.7),
        ((2026, 8), "Saturn", "square", 283.7102787, "2026-08-31 11:12", 13.7104824, 0.05),
        ((2027, 1), "Jupiter", "sextile", 84.3882124, "2027-01-23 13:28", 144.3879561, 0.13),
        ((2027, 2), "Saturn", "conjunction", 11.2359690, "2027-02-11 13:30", 11.2359718, 0.1),
    ],
)
def test_transits_are_exact_in_horizons(
    month: tuple[int, int], planet: str, aspect: str, natal: float, utc: str, lon: float, speed: float
) -> None:
    hits = [e for e in _shown(_run(NYC, *month)) if e["event"] == "transit" and e["planet"] == planet]
    assert utc in {e["utc"] for e in hits if e["aspect"] == aspect}
    angle = {"conjunction": 0, "sextile": 60, "square": 90}[aspect]
    off = abs(abs(norm180(lon - natal)) - angle)
    assert off / speed * 1440 < 40  # minutes


# ── What is chosen ──────────────────────────────────────────────────────────
def test_choice_follows_the_order_and_is_listed_by_date() -> None:
    order = list(ORDER)
    for month in range(1, 13):
        result = _run(NYC, 2027, month)
        assert result == _run(NYC, 2027, month)
        dates = result["dates"]
        assert len(dates) <= 5 and [d["date"] for d in dates] == sorted({d["date"] for d in dates})
        by_place = sorted(dates, key=lambda d: d["place_in_order"])
        assert [d["place_in_order"] for d in by_place] == list(range(1, len(dates) + 1))
        ranks = [order.index(d["chosen_for"]["reason"]["rule"]) for d in by_place]
        assert ranks == sorted(ranks)
        for d in dates:
            assert d["chosen_for"]["reason"]["means"] == ORDER[d["chosen_for"]["reason"]["rule"]]
            assert all(e["local"][:10] == d["date"] for e in (d["chosen_for"], *d["also_that_day"]))
        rest = result["not_chosen"]
        assert rest["count"] == rest["fit_a_rule_but_came_later"] + rest["fit_no_rule"]
        assert rest["count"] + len(_shown(result)) == result["events_found"]
        # days that fit a rule are only passed over if there are five others
        assert len(dates) == 5 or rest["fit_a_rule_but_came_later"] == 0
        assert ("few_dates" in result) == (len(dates) < 3)


def test_more_than_five_days_are_cut() -> None:
    months = [_run(NYC, y, m) for y in (2024, 2025, 2026) for m in range(1, 13)]
    cut = [r for r in months if r["not_chosen"]["fit_a_rule_but_came_later"]]
    assert cut and all(r["count"] == 5 for r in cut)


def test_a_month_with_one_date_is_not_filled_up() -> None:
    result = _run(NYC, 2029, 4)
    assert result["count"] == 1 and result["dates"][0]["date"] == "2029-04-13"
    assert "only 1" in result["few_dates"] and result["not_chosen"]["fit_no_rule"] == 7


def test_eclipses_are_those_of_the_contacts_mode() -> None:
    fields = {"start_date": "2026-08-01", "end_date": "2026-08-31"}
    expected = calculate_full_profile({**NYC, "mode": "eclipse_contacts", **fields})["eclipse_contacts"]
    result = _run(NYC, 2026, 8, reading_tz="UTC")
    ours = [e for e in _shown(result) if e["event"].endswith("eclipse")]
    assert [(e["utc"], e["falls_at"], e["contacts"]) for e in ours] == [
        (e["greatest_utc"], e["falls_at"], e["contacts"]) for e in expected["eclipses"]
    ]
    # the new and full moon of an eclipse are not listed a second time
    assert not {"new_moon", "full_moon"} & {e["event"] for e in _shown(result)}
    assert not {"new_moon", "full_moon"} & set(result["not_chosen"]["by_kind"])


def test_wider_orb_reaches_more() -> None:
    def touched(**fields: Any) -> int:
        return sum(len(e.contacts) for m in range(1, 13) for e in _events(NYC, 2027, m, **fields)[1])

    assert touched(contact_orb=1) < touched() < touched(contact_orb=6)
    assert touched(contact_aspects="axis") < touched() < touched(contact_aspects="major")


# ── The borders of the month ────────────────────────────────────────────────
def test_the_month_is_that_of_the_reader() -> None:
    """Jupiter reaches the sextile to the Ascendant on 31 August 23:30 UTC, already September in Seoul."""

    def jupiter(month: int, zone: str) -> list[str]:
        found, events = _events(NYC, 2026, month, reading_tz=zone)
        return [
            found.local(e.jd).strftime("%Y-%m-%d %H:%M")
            for e in events
            if e.details.get("natal") == "Ascendant" and e.details["planet"] == "Jupiter"
        ]

    assert jupiter(8, "UTC") == ["2026-08-31 23:30"] and jupiter(9, "UTC") == []
    assert jupiter(8, "Asia/Seoul") == [] and jupiter(9, "Asia/Seoul") == ["2026-09-01 08:30"]


@pytest.mark.parametrize(
    ("zone", "year"),
    [
        ("Asia/Seoul", 2026),
        ("America/New_York", 2026),
        ("Pacific/Kiritimati", 2027),
        ("Asia/Amman", 2005),  # the clocks went forward at midnight on 1 April
        ("Asia/Kathmandu", 2024),
    ],
)
def test_months_follow_each_other_without_gap(zone: str, year: int) -> None:
    months = [_events(NYC, year, m, reading_tz=zone) for m in range(1, 13)]
    assert all(a.last == b.first for (a, _), (b, _) in pairwise(months))
    seen = [e.jd for _, events in months for e in events]
    assert seen == sorted(seen)
    # a year cut into months elsewhere has the same events, apart from its two ends
    other = [e.jd for m in range(1, 13) for e in _events(NYC, year, m, reading_tz="UTC")[1]]
    inside = (julian_day(datetime(year, 1, 2)), julian_day(datetime(year, 12, 31)))
    ours, theirs = ([jd for jd in jds if inside[0] < jd < inside[1]] for jds in (seen, other))
    assert ours == pytest.approx(theirs, abs=1e-3)


def test_summer_time() -> None:
    """New York changes its clocks on 8 March 2026: the month starts at UTC-5 and ends at UTC-4."""
    result = _run(NYC, 2026, 3)
    assert (result["month"]["starts_utc"], result["month"]["ends_utc"]) == (
        "2026-03-01 05:00",
        "2026-04-01 04:00",
    )
    month, events = _events(NYC, 2026, 3)
    offsets = {
        (month.local(e.jd).replace(tzinfo=None) - month.utc(e.jd), month.local(e.jd).day > 8) for e in events
    }
    assert offsets == {(timedelta(hours=-5), False), (timedelta(hours=-4), True)}


def test_time_zone_is_named() -> None:
    assert _run(NYC, 2026, 8)["time_zone"]["name"] == "America/New_York"
    assert "default" in _run(NYC, 2026, 8)["time_zone"]["from"]
    assert _run(NYC, 2026, 8, reading_tz="Asia/Seoul")["time_zone"] == {
        "name": "Asia/Seoul",
        "from": "reading_tz",
    }
    no_zone = {k: v for k, v in NYC.items() if k != "tz"}
    zone = _run({**no_zone, "utc_offset": -4}, 2026, 8)["time_zone"]
    assert zone["name"] == "UTC-04:00" and "summer time" in zone["note"]


def test_default_is_the_present_month_of_the_reader() -> None:
    with clock.frozen(datetime(2026, 12, 31, 20, 0)):
        for zone, expected in (("Asia/Seoul", (2027, 1)), ("America/New_York", (2026, 12))):
            data = {**NYC, "mode": "month_highlights", "reading_tz": zone}
            month = calculate_full_profile(data)["month_highlights"]["month"]
            assert (month["target_year"], month["target_month"]) == expected


# ── Edges of signs and years ────────────────────────────────────────────────
def test_sign_changes_at_0_aries_both_ways() -> None:
    """Neptune entered Aries on 30 March 2025 and went back into Pisces on 22 October."""
    for month, enters, place in ((3, "Aries", ("Aries", 0.0)), (10, "Pisces", ("Pisces", 29.99))):
        points = NatalPoints(Native.from_data(dict(NYC)), dict(NYC))
        _, events = _events(NYC, 2025, month)
        e = next(e for e in events if e.kind == "sign_change" and e.details["planet"] == "Neptune")
        there = points.where(e.lon)
        assert e.details["enters"] == enters and e.reason == "slow_sign_change"
        assert (there["sign"], there["deg"]) == place


def test_first_and_last_month() -> None:
    assert _run({**NYC, "year": 1600, "month": 1}, 1600, 2)["events_found"] > 0
    last = _run(NYC, 2200, 12)
    assert last["events_found"] > 0 and last["month"]["ends_utc"].startswith("2201-01-01")


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"target_year": 2201}, "target_year must be between 1600 and 2200"),
        ({"target_year": 1599}, "target_year must be between 1600 and 2200"),
        ({"target_month": 13}, "target_month must be between 1 and 12"),
        ({"target_month": 0}, "target_month must be between 1 and 12"),
        ({"target_month": 2.5}, "target_month must be a whole number"),
        ({"target_month": "May"}, "target_month must be a whole number"),
        ({"target_year": 1990, "target_month": 5}, "before the birth"),
        ({"year": 1599}, "births from 1600 to 2200"),
        ({"reading_tz": "Seoul"}, "reading_tz must be an IANA time zone"),
        ({"reading_tz": ""}, "reading_tz must be an IANA time zone"),
        ({"contact_orb": 20}, "contact_orb must be above 0"),
    ],
)
def test_errors_say_what_to_change(fields: dict[str, Any], message: str) -> None:
    data = {**NYC, "mode": "month_highlights", "target_year": 2026, "target_month": 8, **fields}
    with pytest.raises(InputError, match=message):
        calculate_full_profile(data)


def test_month_of_birth_starts_at_the_birth() -> None:
    result = _run(NYC, 1990, 6)
    assert _shown(result) and all(e["utc"] >= "1990-06-15 18:30" for e in _shown(result))


# ── Birth time ──────────────────────────────────────────────────────────────
def test_without_a_birth_time() -> None:
    for month in range(1, 13):
        result = _run(_without_time(NYC), 2027, month)
        assert {x["what"] for x in result["left_out"]} == {"Ascendant and Midheaven", "houses"}
        for e in _shown(result):
            assert "house" not in e["falls_at"]
            assert e.get("natal") not in ("Ascendant", "Midheaven", "Moon")
            if e["event"] == "transit":
                assert e["uncertain_by_days"] <= 3
            if e["reason"] and e["reason"]["rule"].endswith("on_chart"):
                assert any(c["certain"] for c in e["contacts"])


def test_unknown_time_dates_hold_for_every_hour() -> None:
    """Whatever the hour of birth, the transit is exact within the days stated."""
    checked = 0
    for month in range(1, 13):
        shown = _shown(_run(_without_time(NYC), 2027, month))
        for e in (e for e in shown if e["event"] == "transit"):
            for hour in (0, 23):
                around = [
                    found.utc(x.jd)
                    for m in (month - 1, month, month + 1)
                    if 1 <= m <= 12
                    for found, events in [_events({**NYC, "hour": hour}, 2027, m)]
                    for x in events
                    if all(x.details.get(k) == e[k] for k in ("planet", "aspect", "natal"))
                ]
                off = min(abs(t - datetime.fromisoformat(e["utc"])) for t in around)
                assert off <= timedelta(days=e["uncertain_by_days"] * 1.25 + 0.1), e
                checked += 1
    assert checked >= 6


def test_transits_that_hang_on_the_minute_are_left_out() -> None:
    result = _run(NYC, 2026, 8)
    assert result["transits_left_out"]["which"] == ["Saturn opposition natal Ascendant"]
    for month in range(1, 13):
        for e in _shown(_run(NYC, 2026, month)):
            assert e.get("days_per_minute_of_birth_time", 0) <= 3
    now = next(e for e in _shown(result) if e.get("natal") == "Ascendant" and e["planet"] == "Jupiter")
    # born a minute later, the same transit is exact in the first days of September
    month, events = _events({**NYC, "minute": 31}, 2026, 9)
    moved = next(
        month.utc(e.jd)
        for e in events
        if (e.details.get("natal"), e.details.get("planet")) == ("Ascendant", "Jupiter")
        and e.details["aspect"] == now["aspect"]
    )
    days = (moved - datetime.fromisoformat(now["utc"])) / timedelta(days=1)
    assert days == pytest.approx(now["days_per_minute_of_birth_time"], abs=0.15)


def test_ascendant_at_the_edge_of_a_sign() -> None:
    for minutes in range(14 * 60, 18 * 60):
        birth = {**NYC, "hour": minutes // 60, "minute": minutes % 60}
        result = _run(birth, 2026, 8)
        if "if_birth_time_is_off" in result:
            break
    other = result["if_birth_time_is_off"][0]
    assert "later" in other["birth"] and len(other["houses"]) == len(_shown(result))
    assert any("edge of a sign" in w for w in result["warnings"])


# ── Every way in ────────────────────────────────────────────────────────────
def test_command_line_mcp_and_rest(
    capsys: pytest.CaptureFixture[str], mcp_module: Any, rest_app: Any
) -> None:
    from fastapi.testclient import TestClient

    fields = {"target_year": 2027, "target_month": 2, "reading_tz": "Asia/Seoul"}
    data = {**NYC, "mode": "month_highlights", **fields}
    expected = _run(NYC, 2027, 2, reading_tz="Asia/Seoul")
    assert main(["--json", json.dumps(data)]) == 0
    assert json.loads(capsys.readouterr().out)["month_highlights"] == expected
    assert json.loads(mcp_module.get_month_highlights(**NYC, **fields))["month_highlights"] == expected
    client = TestClient(rest_app)
    for path in ("/chart/month-highlights", "/chart"):
        assert client.post(path, json=data).json()["month_highlights"] == expected
    bad = client.post("/chart/month-highlights", json={**data, "target_month": 13})
    assert bad.status_code == 400 and "target_month" in bad.json()["detail"]
    result = calculate_full_profile({**data, "timezone": "Asia/Seoul"})
    assert result["ignored_fields"] == ["timezone"]
