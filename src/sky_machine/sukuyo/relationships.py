"""Two people: the seat of each lodge counted from the other (三九秘宿), and the modern pair and distance."""

from __future__ import annotations

from typing import Any

from ..inputs import BirthData, InputError
from .chart import RULES, SukuyoBirth, person
from .data import (
    CLASSIC_GOOD,
    CLASSIC_SOURCE,
    DISTANCES,
    MODERN_SOURCE,
    RELATIONS,
    SEAT_ORDER,
    SEATS,
    SUKUYO_SYSTEM,
    lodge_dict,
)

FIELDS = ("partner",)


def seat(own: int, other: int) -> dict[str, Any]:
    """The seat of the lodge ``other`` for a person of the lodge ``own``."""
    step = (other - own) % 27
    han = SEAT_ORDER[step]
    ja, ko, meaning = SEATS[han]
    return {
        "han": han,
        "ko": ko,
        "ja": ja,
        "meaning": meaning,
        "count": step + 1,
        "classic_verdict": "good" if han in CLASSIC_GOOD else "bad",
    }


def distance(a: int, b: int) -> dict[str, Any]:
    """Steps between two lodges by the shorter way round, with the modern band (None for 命, 業 and 胎)."""
    steps = min((a - b) % 27, (b - a) % 27)
    band = None
    if steps not in (0, 9):
        band = next({"name": name, "ja": ja, "ko": ko} for most, name, ja, ko in DISTANCES if steps <= most)
    return {"steps": steps, "band": band}


def relation(a: int, b: int) -> dict[str, str]:
    """The modern name of the pair; the same from either side."""
    han, ja, ko, meaning = RELATIONS[SEAT_ORDER[(b - a) % 27]]
    return {"han": han, "ko": ko, "ja": ja, "meaning": meaning}


def compare(a: int, b: int) -> dict[str, Any]:
    a_seat, b_seat = seat(b, a), seat(a, b)
    return {
        "classic": {
            "personA_is_for_personB": a_seat,
            "personB_is_for_personA": b_seat,
            "source": CLASSIC_SOURCE,
        },
        "modern": {"relation": relation(a, b), "distance": distance(a, b), "source": MODERN_SOURCE},
    }


def _brief(a: int, b: int) -> dict[str, Any]:
    return {
        "personA_lodge": lodge_dict(a),
        "personB_lodge": lodge_dict(b),
        "personA_is_for_personB": SEAT_ORDER[(a - b) % 27],
        "personB_is_for_personA": SEAT_ORDER[(b - a) % 27],
        "relation": relation(a, b),
        "distance": distance(a, b),
    }


def sukuyo_compatibility(data: BirthData) -> dict[str, Any]:
    """Compare the person with ``partner``, both by the same rules, without a score."""
    partner = data.get("partner")
    if not isinstance(partner, dict):
        raise InputError("sukuyo_compatibility needs the other person's birth data in partner")
    a, b = SukuyoBirth.from_data(data), SukuyoBirth.from_data(partner)
    pairs = [(x, y) for x in (a.lodge, *a.other_lodges()) for y in (b.lodge, *b.other_lodges())]
    return {
        "system": SUKUYO_SYSTEM,
        "rules": {**RULES, "score": "none: neither the old text nor this engine gives one"},
        "people": {"personA": person(a), "personB": person(b)},
        **compare(a.lodge, b.lodge),
        "if_a_lodge_is_the_other_one": [_brief(x, y) for x, y in pairs[1:]],
    }
