"""The form of a character reading: the model answer in the guide, and no older rule left beside it."""

import re
from pathlib import Path

from sky_machine.server.common import read_reference
from sky_machine.sukuyo.data import TEMPERAMENTS

from .test_sukuyo_people import people
from .test_sukuyo_sources import FILES, GUIDE

FORM = GUIDE.split("### The form of a character reading\n")[1].split("\n## 4. ")[0]
MODEL = FORM.split("```markdown\n")[1].split("\n```")[0]
SKILL = (Path(__file__).parents[1] / "sky-machine" / "SKILL.md").read_text(encoding="utf-8")


def test_the_model_answer_has_the_headings_in_order() -> None:
    assert re.findall(r"(?m)^#+ .+$", MODEL) == [
        "## 명숙",
        "## 풀이",
        "## 인물들",
        "### 실존 인물",
        "### 픽셔널 캐릭터",
    ]
    assert MODEL.startswith("## 명숙\n류숙 / 독해(毒害)\n")


def test_the_model_reading_is_three_paragraphs_of_plain_prose() -> None:
    reading = MODEL.split("## 풀이\n")[1].split("## 인물들")[0].strip()
    assert len(reading.split("\n\n")) == 3 and reading.startswith("당신은 ")
    assert not re.search(r"[一-鿿]|[|*“”]|숙요|음력", reading)
    assert reading.count('"') % 2 == 0


def test_the_model_names_only_people_of_the_table() -> None:
    rows = {row[0]: row for row in people("sukuyo-lodge-07-ryu")}
    real, fictional = MODEL.split("### 실존 인물\n")[1].split("\n### 픽셔널 캐릭터\n")
    assert all(rows[name][3] == "실존" for name in real.split(", "))
    match = re.fullmatch(r"(『.+』)의 (.+)", fictional)
    assert match and rows[match[2]][3] == "픽션" and rows[match[2]][4].startswith(match[1])


def test_the_form_names_every_class_and_leaves_one_lodge_without() -> None:
    for han, ko, *_ in TEMPERAMENTS:
        assert f"{ko}({han})" in FORM
    assert "For 胃 the line is `위숙` and nothing more" in FORM
    assert "Only `warnings` come before it" in FORM


def test_no_sentence_of_the_model_stands_in_a_lodge_file() -> None:
    for sentence in re.findall(r"[^.\n]{15,}\.", MODEL):
        assert not any(sentence.strip() in read_reference(name) for name in FILES)


def test_no_older_rule_asks_for_what_the_form_leaves_out() -> None:
    texts = [GUIDE, SKILL, read_reference("sukuyo-sources"), *map(read_reference, FILES)]
    for old in (
        "say it first",
        "say both.**",
        "먼저 밝힌다",
        "둘 다 밝힌다",
        "near the start",
        "a line or two on people",
    ):
        assert not any(old in text for text in texts), old
    assert "The form of a character reading" in SKILL
