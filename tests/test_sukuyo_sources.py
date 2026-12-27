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
def test_harsh_words_stay_out_of_the_reading(name: str) -> None:
    today = layers(name)[3]
    reading, never = today.split("말하지 않는다:")
    said = [cell for row in re.findall(r"(?m)^\| (.+) \|$", reading)[2:] for cell in row.split(" | ")[::2]]
    assert not re.search(HARSH, " ".join(said) + reading.split("- **관계에서**")[1])
    assert never.count("\n- ") >= 1
    if lodge(name) in "参柳心尾":
        assert "毒害, 慘毒, 惡性" in never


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
