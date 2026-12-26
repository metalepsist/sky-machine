"""The few dates of one month that stand out for a birth chart, with the reason for each.

Eclipses, new and full moons, stations, sign changes and exact transits are collected, put in a fixed order
and cut to :data:`MOST_DATES` days. The order and its sources are in ``references/western-timing.md``.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone, tzinfo
from functools import cache, partial
from typing import Any
from zoneinfo import ZoneInfo

from .. import clock
from ..angles import norm180
from ..ephemeris import body_longitude, jd_to_datetime, julian_day
from ..inputs import BirthData, InputError
from ..sky.eclipses import eclipses
from ..sky.events import PLANETS
from ..sky.positions import FIRST_YEAR, LAST_YEAR, longitude, tt_to_ut, ut_to_tt
from ..sky.search import SLOW_STEP, STEPS, Track
from ..zodiac import SIGNS
from .eclipse_contacts import (
    ANGLES,
    ASPECT_SETS,
    CONTACT_FIELDS,
    NatalPoints,
    angle_warning,
    check_birth_year,
    contact_state,
    eclipse_point,
)
from .native import Native
from .points import upcoming_moon_phases

FIELDS = ("target_year", "target_month", "reading_tz", *CONTACT_FIELDS)
MOST_DATES = 5
FEW_DATES = 3
#: A transit is dropped if a birth time one minute off, or unknown, moves its date by more days than this.
MOST_DAYS_OFF = 3.0

#: Outermost first: the slower the planet, the rarer the transit.
_TRANSITING = ("Pluto", "Neptune", "Uranus", "Saturn", "Jupiter", "Mars")
_SLOW = _TRANSITING[:-1]
_PERSONAL = ("Sun", "Moon", *ANGLES)
_HARD = tuple(ASPECT_SETS["hard"].values())
_ASPECTS = ASPECT_SETS["major"]

#: What makes a day stand out, most important first. Events that fit none of these are only counted.
ORDER = {
    "eclipse_on_chart": "an eclipse in aspect with a natal point",
    "slow_transit_to_personal_point": "Jupiter to Pluto exactly in conjunction, square or opposition with "
    "the natal Sun, Moon, Ascendant or Midheaven",
    "eclipse": "an eclipse that touches no natal point",
    "moon_on_chart": "a new or full moon in aspect with a natal point",
    "station_on_chart": "a planet turning retrograde or direct in aspect with a natal point",
    "slow_transit": "Jupiter to Pluto exactly in conjunction, square or opposition with another natal "
    "planet, or in sextile or trine with the natal Sun, Moon, Ascendant or Midheaven",
    "mars_transit": "Mars exactly in conjunction, square or opposition with the natal Sun, Moon, Ascendant "
    "or Midheaven",
    "station": "a planet turning retrograde or direct away from the natal points",
    "slow_sign_change": "Jupiter to Pluto entering a sign",
}
_RANK = {reason: i for i, reason in enumerate(ORDER)}


@dataclass
class _Event:
    kind: str
    jd: float  # UT
    lon: float
    reason: str | None  # a key of ORDER
    #: Decides between two events with the same reason: orb first, then the slower planet.
    tie: tuple[float, float]
    details: dict[str, Any]
    contacts: list[dict[str, Any]] = field(default_factory=list)

    @property
    def order(self) -> tuple[float, ...]:
        return (_RANK[self.reason] if self.reason else len(ORDER), *self.tie, self.jd)


class _Month:
    """One calendar month in the time zone of the reader."""

    def __init__(self, native: Native, data: BirthData) -> None:
        self.zone, self.shown_zone = _zone(native, data)
        today = clock.now().replace(tzinfo=timezone.utc).astimezone(self.zone)
        self.year = _whole(data, "target_year", today.year, FIRST_YEAR, LAST_YEAR)
        self.month = _whole(data, "target_month", today.month, 1, 12)
        if (self.year, self.month) < (native.local.year, native.local.month):
            raise InputError(
                f"{self.year}-{self.month:02d} is before the birth on {native.local.date().isoformat()}"
            )
        after = (self.year + self.month // 12, self.month % 12 + 1)
        self.first, self.last = (self._midnight(*m) for m in ((self.year, self.month), after))
        # a minute more on either side: what counts is the date after rounding to the minute
        self.start, self.end = (
            julian_day(t) + pad for t, pad in ((self.first, -1 / 1440), (self.last, 1 / 1440))
        )

    def _midnight(self, year: int, month: int) -> datetime:
        local = datetime(year, month, 1, tzinfo=self.zone)
        return local.astimezone(timezone.utc).replace(tzinfo=None)

    def local(self, jd: float) -> datetime:
        return self.utc(jd).replace(tzinfo=timezone.utc).astimezone(self.zone)

    @staticmethod
    def utc(jd: float) -> datetime:
        return (jd_to_datetime(jd) + timedelta(seconds=30)).replace(second=0, microsecond=0)

    def has(self, jd: float) -> bool:
        at = self.local(jd)
        return (at.year, at.month) == (self.year, self.month)

    def shown(self) -> dict[str, Any]:
        return {
            "target_year": self.year,
            "target_month": self.month,
            "starts_utc": self.first.strftime("%Y-%m-%d %H:%M"),
            "ends_utc": self.last.strftime("%Y-%m-%d %H:%M"),
        }


def _zone(native: Native, data: BirthData) -> tuple[tzinfo, dict[str, str]]:
    name = data.get("reading_tz")
    if name is not None:
        try:
            return ZoneInfo(str(name)), {"name": str(name), "from": "reading_tz"}
        except (KeyError, ValueError, OSError):
            raise InputError(
                f"reading_tz must be an IANA time zone such as Asia/Seoul, got {name!r}"
            ) from None
    hint = "the person may live elsewhere now: ask, and pass reading_tz"
    if native.tz:
        return ZoneInfo(native.tz), {
            "name": native.tz,
            "from": "the birthplace (tz), the default",
            "note": hint,
        }
    offset = timezone(timedelta(hours=native.offset_hours))
    return offset, {
        "name": str(offset),
        "from": "the UTC offset at birth, as no valid tz was given",
        "note": f"summer time is not known from an offset, so times can be an hour off; {hint}",
    }


def _whole(data: BirthData, name: str, default: int, low: int, high: int) -> int:
    value = data.get(name)
    try:
        number = default if value is None else int(value)
        if number != float(default if value is None else value):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise InputError(f"{name} must be a whole number, got {value!r}") from None
    if not low <= number <= high:
        raise InputError(f"{name} must be between {low} and {high}, got {number}")
    return number


class _Collector:
    def __init__(self, month: _Month, points: NatalPoints) -> None:
        self.month, self.points = month, points
        self.born = points.native.span[0]
        self.uncertain: list[str] = []
        start, end = ut_to_tt(month.start), ut_to_tt(month.end)
        self.span = start, end
        self.tracks = {
            body: Track(cache(partial(longitude, body)), start, end, STEPS.get(body, SLOW_STEP))
            for body in ("Sun", *PLANETS)
        }

    def events(self) -> list[_Event]:
        found = [*self._eclipses()]
        eclipsed = [e.jd for e in found]
        found += (e for e in self._moons() if all(abs(e.jd - jd) > 1 for jd in eclipsed))
        for body, track in self.tracks.items():
            found += self._stations(body, track)
            found += self._sign_changes(body, track)
        for body in _TRANSITING:
            found += self._transits(body, self.tracks[body])
        return sorted((e for e in found if self.month.has(e.jd) and e.jd >= self.born), key=lambda e: e.jd)

    def _touching(
        self, kind: str, jd: float, lon: float, reasons: tuple[str, str | None], slow: float, **details: Any
    ) -> _Event:
        """An event that counts for more if it is in aspect with the birth chart."""
        contacts = self.points.contacts(lon)
        sure = [
            c["orb"] if self.points.timed else c["orb"]["greatest"] for c in contacts if c.get("certain", 1)
        ]
        reason = reasons[0] if contact_state(contacts) == "yes" else reasons[1]
        return _Event(kind, jd, lon, reason, (min(sure, default=0.0), slow), details, contacts)

    def _eclipses(self) -> Iterator[_Event]:
        for e in eclipses(*self.span):
            yield self._touching(
                f"{e.kind}_eclipse",
                tt_to_ut(e.tt),
                eclipse_point(e),
                ("eclipse_on_chart", "eclipse"),
                0,
                type=e.type,
            )

    def _moons(self) -> Iterator[_Event]:
        for phase in upcoming_moon_phases(self.month.start, 6):
            if phase["phase"] in ("New Moon", "Full Moon"):
                jd = phase["julian_day"]
                kind = phase["phase"].lower().replace(" ", "_")
                yield self._touching(kind, jd, body_longitude("Moon", jd), ("moon_on_chart", None), 0)

    def _stations(self, body: str, track: Track) -> Iterator[_Event]:
        for t, lon, turns_back in track.turns:
            kind = "retrograde_start" if turns_back else "retrograde_end"
            reasons = ("station_on_chart", "station")
            yield self._touching(kind, tt_to_ut(t), lon, reasons, _slowness(body), planet=body)

    def _sign_changes(self, body: str, track: Track) -> Iterator[_Event]:
        for t in track.crossings(0, 30):
            forward = track.speed(t) > 0
            edge = round(track.at(t) / 30)
            sign = SIGNS[(edge if forward else edge - 1) % 12]
            yield _Event(
                "sign_change",
                tt_to_ut(t),
                edge * 30.0 if forward else edge * 30.0 - 1e-6,
                "slow_sign_change" if body in _SLOW else None,
                (0.0, _slowness(body)),
                {"planet": body, "enters": sign, "motion": "direct" if forward else "retrograde"},
            )

    def _transits(self, body: str, track: Track) -> Iterator[_Event]:
        middle = self.points.moments[len(self.points.moments) // 2]
        for point, natal in middle.items():
            if self.points.timed:
                unsure = self.points.per_minute[point]
            else:
                unsure = max(abs(norm180(m[point] - natal)) for m in self.points.moments)
            for angle, aspect in _ASPECTS.items():
                for side in sorted({angle, -angle % 360}):
                    for t in track.crossings(natal + side):
                        jd = tt_to_ut(t)
                        if not self.month.has(jd):
                            continue
                        days = unsure / max(abs(track.speed(t)), 1e-9)
                        if days > MOST_DAYS_OFF:
                            self.uncertain.append(f"{body} {aspect} natal {point}")
                            continue
                        details: dict[str, Any] = {"planet": body, "aspect": aspect, "natal": point}
                        if point in ("Moon", *ANGLES) or not self.points.timed:
                            key = (
                                "days_per_minute_of_birth_time" if self.points.timed else "uncertain_by_days"
                            )
                            details[key] = math.ceil(days * 10) / 10
                        reason = _transit_reason(body, aspect, point)
                        tie = (0.0, _slowness(body))
                        yield _Event("transit", jd, track.at(t), reason, tie, details)


def _slowness(body: str) -> float:
    return float(_TRANSITING.index(body)) if body in _TRANSITING else float(len(_TRANSITING))


def _transit_reason(body: str, aspect: str, point: str) -> str | None:
    hard, personal = aspect in _HARD, point in _PERSONAL
    if body == "Mars":
        return "mars_transit" if hard and personal else None
    if hard and personal:
        return "slow_transit_to_personal_point"
    return "slow_transit" if hard or personal else None


def _row(e: _Event, month: _Month, points: NatalPoints) -> dict[str, Any]:
    out = {
        "event": e.kind,
        "local": month.local(e.jd).strftime("%Y-%m-%d %H:%M"),
        "utc": month.utc(e.jd).strftime("%Y-%m-%d %H:%M"),
        **e.details,
        "falls_at": points.where(e.lon),
    }
    if e.contacts:
        out["contacts"] = e.contacts
    out["reason"] = None if e.reason is None else {"rule": e.reason, "means": ORDER[e.reason]}
    return out


def _by_kind(events: list[_Event]) -> dict[str, int]:
    return dict(sorted(Counter(e.kind for e in events).items()))


def month_highlights(data: BirthData) -> dict[str, Any]:
    """Up to five dates of ``target_year``-``target_month`` (default: the present month) that stand out."""
    native = Native.from_data(data)
    check_birth_year(native, "month highlights")
    month = _Month(native, data)
    points = NatalPoints(native, data)
    collector = _Collector(month, points)
    events = collector.events()

    days: dict[str, list[_Event]] = {}
    for e in events:
        days.setdefault(month.local(e.jd).date().isoformat(), []).append(e)
    # a day counts for as much as its most important event
    standing = sorted(
        (min(e.order for e in found), day) for day, found in days.items() if any(e.reason for e in found)
    )
    chosen = sorted(day for _, day in standing[:MOST_DATES])
    place_in_order = {day: i + 1 for i, (_, day) in enumerate(standing)}
    dates = []
    for day in chosen:
        found = sorted(days[day], key=lambda e: e.order)
        dates.append(
            {
                "date": day,
                "place_in_order": place_in_order[day],
                "chosen_for": _row(found[0], month, points),
                "also_that_day": [_row(e, month, points) for e in found[1:]],
            }
        )
    rest = [e for day, found in days.items() if day not in chosen for e in found]
    fitting = [e for e in rest if e.reason]

    out: dict[str, Any] = {
        "rules": {
            **points.rules(),
            "order": [{"rule": k, "means": v} for k, v in ORDER.items()],
            "order_is": "a fixed order of kinds of event, made for this engine from what astrologers "
            "commonly stress. It is not a score, a probability or a strength",
            "ties": "the smaller orb, then the slower planet, then the earlier date",
            "one_day": f"events on one local date make one entry; at most {MOST_DATES} dates are chosen",
            "transits": f"Mars to Pluto, exact {', '.join(_ASPECTS.values())}. Left out if one minute of "
            f"birth time, or the unknown birth time, moves the date by more than {MOST_DAYS_OFF:g} days",
        },
        "time_zone": month.shown_zone,
        "month": month.shown(),
        "count": len(dates),
        "dates": dates,
        "events_found": len(events),
        "not_chosen": {
            "count": len(rest),
            "by_kind": _by_kind(rest),
            "fit_a_rule_but_came_later": len(fitting),
            "fit_no_rule": len(rest) - len(fitting),
        },
    }
    if collector.uncertain:
        out["transits_left_out"] = {
            "count": len(collector.uncertain),
            "which": collector.uncertain,
            "why": "their day depends on the exact birth time",
        }
    shown = [e for day in chosen for e in days[day]]
    named = ((f"{e.kind} {month.utc(e.jd):%Y-%m-%d %H:%M}", e.lon) for e in shown)
    about_time, warnings = points.birth_time(named)
    out.update(about_time)
    warnings += angle_warning(c for e in shown for c in e.contacts)
    if any("days_per_minute_of_birth_time" in e.details for e in shown):
        warnings.append(
            "days_per_minute_of_birth_time says how many days a transit moves for each minute the birth time "
            "is off: with a rounded birth time, give such a date as a period"
        )
    if any("uncertain_by_days" in e.details for e in shown):
        warnings.append(
            "uncertain_by_days is how far a date can be off either way, as the birth time is unknown"
        )
    out["warnings"] = warnings
    if len(dates) < FEW_DATES:
        out["few_dates"] = (
            f"only {len(dates)} of this month's days fit a rule. That is the result: do not add others"
        )
    out["precision_note"] = (
        "dates and local times are in time_zone. With an exact birth time, events are good to 2 minutes for "
        "the Moon to Mars, 20 for Jupiter and Saturn, and an hour for Uranus, Neptune and Pluto, or more "
        "where a planet almost stands still: close to midnight the date can be the one next to it"
    )
    out["note"] = (
        "These are dates to look at, not events that will happen, and the order says nothing about how good "
        "or bad a day is. For each date give one sentence of grounds and one thing to do."
    )
    return out
