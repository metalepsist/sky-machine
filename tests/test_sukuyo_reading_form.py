"""The form of a character reading: the model answer in the guide, and no older rule left beside it."""

import re
from collections import Counter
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
    assert "`위숙(危) / 경조(輕躁)`, and for 胃 `위숙(胃)` and nothing more" in FORM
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


def shape(name: str) -> dict[str, str]:
    text = read_reference(name).split("**풀이의 모양** (성격 풀이에만 쓴다. 쓰는 방식이지 문구가 아니다):\n")[
        1
    ]
    return dict(re.findall(r"(?m)^- ([^:]+): (.+)$", text.split("\n\n")[0]))


def test_the_shapes_are_dealt_out_so_that_answers_do_not_sound_alike() -> None:
    shapes = [shape(name) for name in FILES]
    parts = ["첫째 문단", "둘째 문단", "셋째 문단"]
    assert all(list(one) == [*parts, "장면", "옛글의 말"] for one in shapes)
    for part in parts:
        assert max(Counter(one[part] for one in shapes).values()) <= 6
    assert len({tuple(one[part] for part in parts) for one in shapes}) == len(FILES)
    assert len({one["장면"] for one in shapes}) == len(FILES)


def test_an_old_saying_is_allowed_in_few_lodges_and_only_from_the_lodge_itself() -> None:
    allowed = 0
    for name in FILES:
        saying = shape(name)["옛글의 말"]
        if saying == "쓰지 않는다":
            continue
        allowed += 1
        phrase = re.fullmatch(r'한 번 써도 된다: "(.+)" \(1-가\)', saying)
        assert phrase, name
        own = read_reference(name).split("**1-가.**")[1].split("**1-나.**")[0]
        assert phrase[1][:-3] in "".join(re.findall(r"\*\*(.+?)\*\*", own)), name
    assert allowed <= len(FILES) // 3


def test_lines_kept_until_asked_are_barred_in_other_words_too() -> None:
    assert "**말하지 않는다 is binding, in other words too.**" in FORM
    assert "부모라는 말을 빼고 돌려 말하는 것도 꺼내는 것이다" in read_reference("sukuyo-lodge-08-sei")
