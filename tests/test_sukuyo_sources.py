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
#: Classes whose old name speaks of harm: the reading says the name first. Add 猛惡 with its first file.
HARSH_CLASSES = {"毒害": '毒害(독해)이고, 글자 뜻은 "독"과 "해침"이다'}
NO_VERDICT = "그 사람에 대한 판정이 아니다"


def layers(name: str) -> list[str]:
    parts = re.split(r"(?m)^(?=## )", read_reference(name))[1:]
    assert [part.startswith(title) for part, title in zip(parts, LAYERS, strict=True)] == [True] * 4
    return parts


def quotes(text: str) -> str:
    return "".join(line for line in text.splitlines() if line.startswith(">"))


def lodge(name: str) -> str:
    return LODGES[int(name.split("-")[2]) - 1][0]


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


def test_no_two_lodges_share_a_thing_to_try() -> None:
    tips = [tip for name in FILES for tip in re.findall(r"(?m)^  - [^:]+: (.+) \(근거", layers(name)[3])]
    assert len(tips) == len(set(tips)) >= 2 * len(FILES)


@pytest.mark.parametrize("name", FILES)
def test_a_harsh_class_is_said_first_and_never_as_a_verdict(name: str) -> None:
    today = layers(name)[3]
    reading, never = today.split("말하지 않는다:")
    title = next(title for title, _, _, members in TEMPERAMENTS if lodge(name) in members)
    # The paragraph that names the class is the only place in the reading where its words may stand.
    if title in HARSH_CLASSES:
        first, reading = reading.split("\n\n", 2)[1:]
        assert first.startswith("**먼저 밝힌다**: ")
        assert HARSH_CLASSES[title] in first and NO_VERDICT in first
        assert not re.search("慘毒|惡性|조심|위험", first)
        assert "성격이나 판정으로 말하지 않는다" in never
    else:
        assert "먼저 밝힌다" not in today
    said = [cell for row in re.findall(r"(?m)^\| (.+) \|$", reading)[2:] for cell in row.split(" | ")[::2]]
    assert not re.search(HARSH, " ".join(said) + reading.split("- **관계에서**")[1])
    assert never.count("\n- ") >= 1


def test_a_good_lodge_in_a_harsh_class_gets_no_invented_reason() -> None:
    first = layers("sukuyo-lodge-16-shin")[3].split("\n\n")[1]
    assert "좋은 말뿐이다" in first and "원문은 왜 이 분류에 넣었는지 말하지 않는다" in first


def test_the_gap_in_the_manuscript_list_is_shown_not_filled() -> None:
    for name in ("sukuyo-lodge-12-kaku", "sukuyo-lodge-15-bo"):
        text, _, _, today = layers(name)
        assert "> 凡觜奎〔" in text and "| 觜奎 | 觜角房奎 |" in text
        assert "이름이 없다" in text.split("**1-나.")[1].split("\n")[0]
        for row in re.findall(r"(?m)^\| .*(?:柔輭溫良|愛典教).*$", today):
            assert "이름이 없음" in row


def test_a_temperament_has_one_text_in_all_its_files() -> None:
    for title, _, _, members in TEMPERAMENTS:
        names = [name for name in FILES if lodge(name) in members]
        if not names:
            continue
        assert len(names) == len(members), title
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
        "sukuyo-lodge-05-sei",
        "sukuyo-lodge-02-hitsu.md",
        "sukuyo-lodge-",
        "../references/sukuyo-lodge-02-hitsu",
        "./sukuyo-lodge-02-hitsu",
        "/etc/hosts",
        "../server/common",
    ):
        assert get_astrology_reference(bad).startswith("Error: Reference for ")
        assert client.get(f"/reference/{quote(bad, safe='')}").status_code in (400, 404)
