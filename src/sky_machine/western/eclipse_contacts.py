"""Where eclipses fall in a birth chart: the house, and the aspects to natal planets and angles.

Sources and choices are in ``references/western-timing.md``. The eclipses are those of
:mod:`sky_machine.sky.eclipses`, the positions those of the natal chart.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from typing import Any

from ..angles import norm180
from ..ephemeris import tropical_longitudes
from ..inputs import BirthData, InputError
from ..planets import TEN_PLANETS
from ..sky.eclipses import Eclipse
from ..sky.events import ECLIPSE_NOTE, eclipse_row, find_eclipses
from ..sky.positions import FIRST_YEAR, LAST_YEAR
from ..zodiac import SIGNS
from .data import HOUSE_MEANINGS
from .native import Native, choice, close, margin, place, shifted, sign_index

#: What decides which contacts count; ``month_highlights`` reads these too.
CONTACT_FIELDS = ("contact_aspects", "contact_orb")
FIELDS = ("start_date", "end_date", "kind", *CONTACT_FIELDS)
ASPECT_SETS = {
    "hard": {0: "conjunction", 90: "square", 180: "opposition"},
    "axis": {0: "conjunction", 180: "opposition"},
    "major": {0: "conjunction", 60: "sextile", 90: "square", 120: "trine", 180: "opposition"},
}
DEFAULT_ORB = 3.0
MAX_ORB = 10.0
ANGLES = ("Ascendant", "Midheaven")
#: Points that move far enough in a few minutes for the birth time to matter.
_FAST = ("Moon", *ANGLES)
_NEEDS_TIME = "they move 1° in about 4 minutes, so they need the birth time and place"


def check_birth_year(native: Native, what: str) -> None:
    if not FIRST_YEAR <= native.local.year <= LAST_YEAR:
        raise InputError(f"{what} are calculated for births from {FIRST_YEAR} to {LAST_YEAR}")


class NatalPoints:
    """The planets and angles of a birth chart, and what is in aspect with them.

    Without a birth time each planet is followed through the whole day of birth, hour by hour.
    """

    def __init__(self, native: Native, data: BirthData) -> None:
        self.native = native
        self.timed = native.time_known
        self.has_angles = native.time_known and native.has_place
        self.set = choice(data, "contact_aspects", tuple(ASPECT_SETS))
        self.orb = _orb(data)
        first, last = native.span
        steps = 0 if self.timed else 24
        self.moments = [self._at(first + (last - first) * i / max(steps, 1)) for i in range(steps + 1)]
        soon = self._at(native.jd + 1 / 1440)
        self.per_minute = {p: abs(norm180(soon[p] - lon)) for p, lon in self.moments[0].items()}

    def _at(self, jd: float) -> dict[str, float]:
        lons = tropical_longitudes(jd)
        out = {p: lons[p] for p in TEN_PLANETS}
        if self.has_angles:
            out["Ascendant"], out["Midheaven"] = self.native.angles(jd)
        return out

    @property
    def ascendant(self) -> float | None:
        return self.moments[0]["Ascendant"] if self.has_angles else None

    def where(self, lon: float) -> dict[str, Any]:
        """Sign, degree and, if the ascendant is known, the house of a longitude."""
        out = place(lon)
        if self.ascendant is not None:
            out["house"] = self.house(lon, sign_index(self.ascendant))
            out["topics"] = HOUSE_MEANINGS[out["house"]]
        return out

    @staticmethod
    def house(lon: float, rising: int) -> int:
        return (sign_index(lon) - rising) % 12 + 1

    def contacts(self, lon: float) -> list[dict[str, Any]]:
        """Natal points in aspect with ``lon``, tightest first."""
        rows = []
        for point in self.moments[0]:
            for angle, aspect in ASPECT_SETS[self.set].items():
                low, high = min(
                    self._distance([norm180(lon - side - m[point]) for m in self.moments])
                    for side in {angle, -angle % 360}
                )
                if low > self.orb:
                    continue
                row: dict[str, Any] = {"point": point, "aspect": aspect}
                if self.timed:
                    row["orb"] = round(low, 2)
                    if point in _FAST:
                        row["degrees_per_minute_of_birth_time"] = round(self.per_minute[point], 3)
                else:
                    row["orb"] = {"least": round(low, 2), "greatest": round(high, 2)}
                    row["certain"] = high <= self.orb
                rows.append((low, high, row))
        return [row for _, _, row in sorted(rows, key=lambda r: r[:2])]

    @staticmethod
    def _distance(offsets: list[float]) -> tuple[float, float]:
        """Smallest and largest distance from exact during the day."""
        far = [abs(x) for x in offsets]
        passes = any(a * b < 0 and abs(a - b) < 90 for a, b in zip(offsets, offsets[1:], strict=False))
        return 0.0 if passes else min(far), max(far)

    # ── what the output says about the birth data ──
    def rules(self) -> dict[str, Any]:
        return {
            "contact_aspects": self.set,
            "aspects": list(ASPECT_SETS[self.set].values()),
            "contact_orb": self.orb,
            "orb_is": "how far from exact a contact may be, in degrees, the same for every point. "
            "Practitioners differ, from 1 to 5",
            "natal_points": "the ten planets, the Ascendant and the Midheaven. An opposition to the "
            "Ascendant is a conjunction with the Descendant, one to the Midheaven a "
            "conjunction with the lower heaven (IC)",
            "houses": "whole signs from the Ascendant",
        }

    def left_out(self) -> list[dict[str, str]]:
        if self.has_angles:
            return []
        return [
            {"what": "Ascendant and Midheaven", "why": _NEEDS_TIME},
            {"what": "houses", "why": "they are counted from the Ascendant"},
        ]

    def birth_time(self, places: Iterable[tuple[str, float]]) -> tuple[dict[str, Any], list[str]]:
        """What a wrong or missing birth time does to the houses of ``places``, named longitudes."""
        out: dict[str, Any] = {}
        warnings = []
        if left_out := self.left_out():
            out["left_out"] = left_out
        if not self.timed:
            warnings.append(
                "the birth time is not known: there are no houses and no contacts with the Ascendant and the "
                "Midheaven, and each orb is given from its least to its greatest during the day of birth. A "
                "contact with certain false holds only for part of that day; for the Moon, which moves about "
                "13° in a day, that is the rule"
            )
        elif not self.has_angles:
            warnings.append(
                "the birthplace is not known: there are no houses and no contacts with the angles"
            )
        else:
            changes = self.native.nearest_change(lambda jd: sign_index(self.native.angles(jd)[0]))
            out["birth_time_margin"] = margin(changes)
            if near := close(changes):
                named = list(places)
                out["if_birth_time_is_off"] = [
                    {
                        "birth": shifted(minutes),
                        "ascendant": SIGNS[rising],
                        "houses": {name: self.house(lon, rising) for name, lon in named},
                    }
                    for minutes, rising in near
                ]
                warnings.append(
                    f"the Ascendant is close to the edge of a sign: with the birth {shifted(near[0][0])}, "
                    "every house number would be another. Ask how exact the birth time is, and "
                    "give both results"
                )
        return out, warnings


def angle_warning(rows: Iterable[dict[str, Any]]) -> list[str]:
    if not any(c["point"] in ANGLES for c in rows):
        return []
    return [
        "a contact with the Ascendant or the Midheaven is only as good as the birth time: "
        "degrees_per_minute_of_birth_time says how far the orb moves for each minute"
    ]


def _orb(data: BirthData) -> float:
    value = data.get("contact_orb")
    try:
        orb = DEFAULT_ORB if value is None else float(value)
    except (TypeError, ValueError):
        orb = -1.0
    if not 0 < orb <= MAX_ORB:
        raise InputError(f"contact_orb must be above 0 and at most {MAX_ORB:g} degrees, got {value!r}")
    return orb


def eclipse_point(e: Eclipse) -> float:
    """The degree that is eclipsed: the Sun's in a solar eclipse, the Moon's in a lunar one."""
    return e.sun if e.kind == "solar" else e.moon


def contact_state(contacts: list[dict[str, Any]]) -> str:
    if any(c.get("certain", True) for c in contacts):
        return "yes"
    return "possible" if contacts else "none"


def eclipse_contacts(data: BirthData) -> dict[str, Any]:
    """Eclipses from ``start_date`` (default today) to ``end_date`` (default a year later), on the chart."""
    native = Native.from_data(data)
    check_birth_year(native, "eclipse contacts")
    shown, kind, found = find_eclipses(data)
    if date.fromisoformat(shown["start_date"]) < native.local.date():
        raise InputError(f"start_date {shown['start_date']} is before the birth on {native.local.date()}")
    points = NatalPoints(native, data)
    rows = []
    for e in found:
        contacts = points.contacts(eclipse_point(e))
        rows.append(
            {
                **eclipse_row(e),
                "falls_at": points.where(eclipse_point(e)),
                "contact": contact_state(contacts),
                "contacts": contacts,
            }
        )
    out: dict[str, Any] = {
        "rules": {
            **points.rules(),
            "eclipse_point": "the Sun's degree in a solar eclipse, the Moon's in a lunar one, both at the "
            "greatest eclipse",
        },
        "range": shown,
        "kind": kind,
        "count": len(rows),
        "count_by_contact": {s: sum(r["contact"] == s for r in rows) for s in ("yes", "possible", "none")},
        "eclipses": rows,
    }
    named = ((r["greatest_utc"], eclipse_point(e)) for r, e in zip(rows, found, strict=True))
    about_time, warnings = points.birth_time(named)
    out.update(about_time)
    out["warnings"] = warnings + angle_warning(c for r in rows for c in r["contacts"])
    out["precision_note"] = (
        "times are UTC, within half a minute of NASA's list; orbs are good to about 0.01° if the birth time "
        "is exact"
    )
    out["eclipse_note"] = ECLIPSE_NOTE
    out["note"] = (
        "An eclipse with contact none touches no natal point within the orb: say so, and do not look for "
        "another link. A contact names a part of life to look at in the months around the eclipse. It does "
        "not announce an event, and an eclipse is not a bad sign."
    )
    return out
