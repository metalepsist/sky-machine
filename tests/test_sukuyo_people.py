"""The people of the same lodge at the end of every lodge file: the engine counts their birthdays again."""

import re

import pytest

from sky_machine.server.common import read_reference
from sky_machine.sukuyo.chart import sukuyo_chart

from .test_sukuyo_sources import FILES, GUIDE, HARSH, layers, lodge, sections

ZONES = {"한국": "Asia/Seoul", "일본": "Asia/Tokyo", "중국": "Asia/Shanghai", "홍콩": "Asia/Hong_Kong"}
HEAD = "| 이름 | 생년월일 | 나라 | 구분 | 하는 일 또는 작품 | 생일 출처 |\n" + "| --- " * 6 + "|\n"


def people(name: str) -> list[list[str]]:
    table = sections(name)[4].split(HEAD)[1].split("\n\n")[0]
    return [line.strip("| ").split(" | ") for line in table.strip().splitlines()]


def notes(name: str) -> list[str]:
    return re.findall(r"(?m)^- (.+)$", sections(name)[4])


@pytest.mark.parametrize("name", FILES)
def test_every_birthday_gives_the_lodge_and_every_open_point_is_noted(name: str) -> None:
    for person, date, country, *_ in people(name):
        year, month, day = map(int, re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", date).groups())  # type: ignore[union-attr]
        birth = {"year": year, "month": month, "day": day, "tz": ZONES[country], "time_known": False}
        chart = sukuyo_chart(birth)
        assert chart["birth_lodge"]["han"] == lodge(name), person
        # A warning means that the lodge can be another: the note names the person and that lodge.
        # Only the country of birth may leave it open: nobody born in a leap month is listed.
        for warning in chart["warnings"]:
            assert warning["rule"] == "birthplace", (person, warning["rule"])
            other = f"{warning['other_lodge']['han']} {warning['other_lodge']['ko']}"
            wanted = (person, "밤 11시 이후", other)
            assert any(all(part in note for part in wanted) for note in notes(name)), person


@pytest.mark.parametrize("name", FILES)
def test_three_to_five_people_with_country_kind_work_and_source(name: str) -> None:
    rows = people(name)
    assert 3 <= len(rows) <= 5
    for row in rows:
        assert len(row) == 6 and all(row)
        _, _, country, kind, work, source = row
        if kind == "픽션":
            assert re.fullmatch(r"『.+』 \((만화|게임|영화|애니메이션)\)", work) and country == "일본"
            assert re.fullmatch(r"[a-z-]+\.fandom\.com, .+", source)
        else:
            assert kind == "실존" and "『" not in work
            assert re.fullmatch(r"위키데이터 Q\d+, 위키백과\([한영중일·]+\)", source)


def test_nobody_is_listed_twice() -> None:
    rows = [row for name in FILES for row in people(name)]
    for column in (0, 5):
        values = [row[column] for row in rows]
        assert len(values) == len(set(values))


@pytest.mark.parametrize("name", FILES)
def test_people_stay_apart_from_the_old_text_and_the_reading(name: str) -> None:
    section = sections(name)[4]
    assert "풀이의 근거가 아니다" in section
    assert not re.search(HARSH + "|猛惡|輕躁|急速|安重|和善|剛柔|성격", section)
    four = "".join(layers(name))
    for person, *_ in people(name):
        if len(person) > 2:  # names of one or two syllables can be part of other words
            assert person not in four


def test_the_guide_has_the_rules_for_people() -> None:
    rules = GUIDE.split("### People of the same lodge\n")[1].split("\n## ")[0]
    for rule in (
        "**Never evidence.**",
        "**No reading of real people.**",
        "**Nobody from memory.**",
        "leave the people out unless the user asks",
        "can differ by medium or edition",
        "**Character reading:** names only",
    ):
        assert rule in rules
    assert "People of the same lodge" in read_reference("sukuyo-lodge-01-bo")
