"""The files with the old text of single lodges: their list, their four layers, and reading them by server."""

import re
from importlib import resources
from typing import Any
from urllib.parse import quote

import pytest

from sky_machine.server.common import SUKUYO_FILES, read_reference, reference_names
from sky_machine.sukuyo.data import LODGES, TEMPERAMENTS

LAYERS = ["## 1층. 한문 원문", "## 2층. 한국어 번역", "## 3층. 낙샤트라 비교", "## 4층. 오늘날의 해석"]
FILES = [name for name in reference_names() if name.startswith("sukuyo-lodge-")]
GUIDE = read_reference("sukuyo")
HARSH = "독해|잔인|악한|악독|사나|사납|모질|독하|독한|해치|해로|毒|慘|惡性"
#: Classes whose old name speaks of harm: explained to users who ask, only named in a character reading.
HARSH_CLASSES = {
    "毒害": '毒害(독해)이고, 글자 뜻은 "독"과 "해침"이다',
    "猛惡": '猛惡(맹악)이고, 글자 뜻은 "사나움"과 "악함"이다',
}
NO_VERDICT = "그 사람에 대한 판정이 아니다"
HARSH_LINE = "이 분류에 태어난 사람을 거칠게 적은 문장도 있다"
#: The four lists put this lodge in different groups, so its file names none. The engine keeps one of them.
UNSETTLED = "sukuyo-lodge-27-i"


def sections(name: str) -> list[str]:
    parts = re.split(r"(?m)^(?=## )", read_reference(name))[1:]
    assert len(parts) == 5 and parts[4].startswith("## 같은 숙의 인물\n")
    return parts


def layers(name: str) -> list[str]:
    parts = sections(name)[:4]
    assert [part.startswith(title) for part, title in zip(parts, LAYERS, strict=True)] == [True] * 4
    return parts


def quotes(text: str) -> str:
    return "".join(line for line in text.splitlines() if line.startswith(">"))


def lodge(name: str) -> str:
    return LODGES[int(name.split("-")[2]) - 1][0]


def temperament(name: str) -> str | None:
    if name == UNSETTLED:
        return None
    return next(title for title, _, _, members in TEMPERAMENTS if lodge(name) in members)


def test_every_lodge_has_its_file() -> None:
    assert [lodge(name) for name in FILES] == [han for han, *_ in LODGES]


def test_the_guide_names_every_lodge_file_and_no_other() -> None:
    named = re.findall(r"(\S) `(sukuyo-lodge-[\w-]+)\.md`", GUIDE)
    assert sorted(name for _, name in named) == FILES
    for han, name in named:
        number, sound = name.removeprefix("sukuyo-lodge-").split("-")
        assert LODGES[int(number) - 1][:2] == (han, sound.capitalize())
        assert read_reference(name).startswith(f"# {LODGES[int(number) - 1][2]}숙 {han}宿 ")
    assert (resources.files("sky_machine") / "references" / "sukuyo-sources.md").is_file()


@pytest.mark.parametrize("name", FILES)
def test_layers_stay_apart(name: str) -> None:
    text, translation, nakshatra, today = layers(name)
    for part in ("1-가", "1-나", "1-다", "1-라"):
        assert f"**{part}." in text and f"**{part}.**" in translation
    assert "**본명숙 풀이에 쓰지 않는다.**" in nakshatra
    title = re.match(r"## 3층\. 낙샤트라 비교: (.+) \((.+)\)", nakshatra)
    assert title
    assert not re.search("|".join(["낙샤트라", "Iyer", *title.groups()]), text + translation + today)


@pytest.mark.parametrize("name", FILES)
def test_every_mark_has_its_row_and_every_modern_line_its_ground(name: str) -> None:
    text, _, _, today = layers(name)
    marks = [int(n) for n in re.findall(r"〔(\d+)〕", quotes(text))]
    rows = [int(n) for n in re.findall(r"(?m)^\| (\d+) \|", text)]
    assert rows == list(range(1, len(rows) + 1)) and marks == rows
    # The ground is a phrase about people born under the lodge, or a day's work that is marked as an image.
    plain = re.sub(r"〔\d+〕", "", quotes(text))
    people = "".join(re.findall(r"\*\*(.+?)\*\*", plain))
    grounds = re.findall(r"(?m)^\| [^|]+ \| ([^|]+) \|", today)[2:]
    assert len(grounds) == 5
    for ground in grounds:
        for phrase in re.sub(r"\(.*?\)", "", ground).split(","):
            assert phrase.strip() in (plain if "비유로만" in ground else people), phrase


@pytest.mark.parametrize("name", FILES)
def test_two_or_three_things_to_try_each_with_situation_and_ground(name: str) -> None:
    text, _, _, today = layers(name)
    people = "".join(re.findall(r"\*\*(.+?)\*\*", re.sub(r"〔\d+〕", "", quotes(text))))
    tips = today.split("- **해볼 것** (상황에 맞는 하나만):\n")[1].split("\n\n")[0].splitlines()
    assert 2 <= len(tips) <= 3
    situations = []
    for tip in tips:
        match = re.fullmatch(r"  - ([^:]+때): (.+) \(근거: ([^()]+)\)", tip)
        assert match, tip
        situations.append(match[1])
        for phrase in match[3].split(", "):
            assert phrase in people, phrase
    assert len(set(situations)) == len(tips)


def test_the_modern_japanese_reading_stands_in_one_lodge_and_apart_from_the_old_text() -> None:
    title = "**현대 일본의 해석**"
    assert [name for name in FILES if "현대 일본의 해석" in read_reference(name)] == ["sukuyo-lodge-07-ryu"]
    *old, today = layers("sukuyo-lodge-07-ryu")
    assert title in today and not any("현대 일본" in part or "직감" in part for part in old)
    part = today.split(title)[1].split("**풀이의 모양**")[0]
    assert part.startswith(" (숙요경의 말이 아니다. 八雲院, https://yakumoin.net/, 2026-12-28에 봄.")
    assert "직감과 빠른 행동은 『숙요경』에 근거가 없다" in part and "輭眼의 뜻은 정해지지 않았으니" in part
    assert "출처를 말하지 않는다. 옛글의 말처럼 쓰지 않는다" in part
    assert "Never carry it to another lodge" in GUIDE


def test_no_two_lodges_share_a_thing_to_try() -> None:
    tips = [tip for name in FILES for tip in re.findall(r"(?m)^  - [^:]+: (.+) \(근거", layers(name)[3])]
    assert len(tips) == len(set(tips)) >= 2 * len(FILES)


@pytest.mark.parametrize("name", FILES)
def test_a_class_is_explained_when_asked_and_never_as_a_verdict(name: str) -> None:
    today = layers(name)[3]
    reading, never = today.split("말하지 않는다:")
    title = temperament(name)
    asked = "**물을 때 밝힌다**: 성격 풀이에는 분류 이름만 적고 이 문단은 옮기지 않는다. "
    # The paragraph that names the class is the only place in the reading where its words may stand.
    if title in HARSH_CLASSES:
        first, reading = reading.split("\n\n", 2)[1:]
        assert first.startswith(asked)
        assert HARSH_CLASSES[title] in first and NO_VERDICT in first and HARSH_LINE in first
        assert not re.search("慘毒|惡性|조심|위험", first)
        assert "성격이나 판정으로 말하지 않는다" in never
    elif title == "輕躁":
        first, reading = reading.split("\n\n", 2)[1:]
        assert first.startswith(asked) and "輕躁(경조)" in first
        assert "가볍고 얕거나, 그렇지 않으면 곧고 평온하다" in first
        assert "두 갈래 가운데 하나를 골라" in never
    elif title is None:
        first, reading = reading.split("\n\n", 2)[1:]
        assert first.startswith(
            "**물을 때 밝힌다**: 성격 풀이에는 숙 이름과 한자만 적고 이 문단은 옮기지 않는다. "
        )
        assert "책마다 다르게 적혀 있다" in first and not re.search("急速|猛惡|毒害|경조", first + reading)
    else:
        assert "밝힌다**" not in today
    said = [cell for row in re.findall(r"(?m)^\| (.+) \|$", reading)[2:] for cell in row.split(" | ")[::2]]
    assert not re.search(HARSH, " ".join(said) + reading.split("- **관계에서**")[1])
    assert never.count("\n- ") >= 1


def test_a_good_lodge_in_a_harsh_class_gets_no_invented_reason() -> None:
    for name, fact in (("sukuyo-lodge-16-shin", "좋은 말뿐이다"), ("sukuyo-lodge-09-cho", "거친 말이 없고")):
        first = layers(name)[3].split("\n\n")[1]
        assert fact in first and "원문은 왜 이 분류에 넣었는지 말하지 않는다" in first


def test_the_lodge_with_differing_lists_is_left_unsettled() -> None:
    text, _, _, today = layers(UNSETTLED)
    assert "**1-나. 기질 분류: 정하지 않음.**" in text
    assert (
        "| 상권 (화면 19) | 어느 분류에도 이름이 없음 | 急速 |" in text
        and "| 하권 (화면 41) | 猛惡 | 猛惡 |" in text
    )
    # The engine still gives one of the four; the file and the guide both forbid passing it on.
    assert next(title for title, _, _, members in TEMPERAMENTS if lodge(UNSETTLED) in members) == "急速"
    assert "엔진이 내놓는 急速(급속)도 마찬가지다" in today.split("말하지 않는다:")[1]
    assert "| 胃 위 | not settled" in GUIDE and "- **胃: no class.**" in GUIDE


def test_the_gap_in_the_manuscript_list_is_shown_not_filled() -> None:
    for name in ("sukuyo-lodge-12-kaku", "sukuyo-lodge-15-bo"):
        text, _, _, today = layers(name)
        assert "> 凡觜奎〔" in text and "| 觜奎 | 觜角房奎 |" in text
        assert "이름이 없다" in text.split("**1-나.")[1].split("\n")[0]
        for row in re.findall(r"(?m)^\| .*(?:柔輭溫良|愛典教).*$", today):
            assert "이름이 없음" in row


def test_a_temperament_has_one_text_in_all_its_files() -> None:
    for title, _, _, members in TEMPERAMENTS:
        names = [name for name in FILES if temperament(name) == title]
        assert {lodge(name) for name in names} == set(members) - {lodge(UNSETTLED)}
        for part in ("1-나", "1-라"):
            texts = set()
            for name in names:
                section = layers(name)[0].split(f"**{part}.")[1].split("\n\n")[1]
                texts.add(re.sub(r"〔\d+〕", "", section))
            assert len(texts) == 1, (title, part)
            assert len({re.findall(rf"(?m)^\*\*{part}\.\*\* .*$", layers(name)[1])[0] for name in names}) == 1


def test_both_servers_read_the_listed_files_and_nothing_else(rest_app: Any) -> None:
    pytest.importorskip("mcp")
    from fastapi.testclient import TestClient

    from sky_machine.server.mcp_server import get_astrology_reference

    client = TestClient(rest_app)
    assert sorted(SUKUYO_FILES) == [*FILES, "sukuyo-sources"]
    for name in SUKUYO_FILES:
        assert get_astrology_reference(name) == read_reference(name)
        assert client.get(f"/reference/{name}").json() == {"content": read_reference(name)}
    for bad in (
        "sukuyo-lodge-05-shin",
        "sukuyo-lodge-02-hitsu.md",
        "sukuyo-lodge-",
        "../references/sukuyo-lodge-02-hitsu",
        "./sukuyo-lodge-02-hitsu",
        "/etc/hosts",
        "../server/common",
    ):
        assert get_astrology_reference(bad).startswith("Error: Reference for ")
        assert client.get(f"/reference/{quote(bad, safe='')}").status_code in (400, 404)
