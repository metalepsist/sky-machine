"""The files with the old text of single lodges: which exist, and that their four layers stay apart."""

import re
from importlib import resources

import pytest

from sky_machine.server.common import read_reference, reference_names
from sky_machine.sukuyo.data import LODGES

LAYERS = ["## 1층. 한문 원문", "## 2층. 한국어 번역", "## 3층. 낙샤트라 비교", "## 4층. 오늘날의 해석"]
FILES = [name for name in reference_names() if name.startswith("sukuyo-lodge-")]
GUIDE = read_reference("sukuyo")


def layers(name: str) -> list[str]:
    parts = re.split(r"(?m)^(?=## )", read_reference(name))[1:]
    assert [part.startswith(title) for part, title in zip(parts, LAYERS, strict=True)] == [True] * 4
    return parts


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
    assert not re.search("낙샤트라|로히니|아슐레샤|Iyer", text + today)


@pytest.mark.parametrize("name", FILES)
def test_every_mark_has_its_row_and_every_modern_line_its_ground(name: str) -> None:
    text, _, _, today = layers(name)
    quotes = "".join(line for line in text.splitlines() if line.startswith(">"))
    marks = [int(n) for n in re.findall(r"〔(\d+)〕", quotes)]
    rows = [int(n) for n in re.findall(r"(?m)^\| (\d+) \|", text)]
    assert rows == list(range(1, len(rows) + 1)) and marks == rows
    plain = re.sub(r"〔\d+〕", "", quotes)
    grounds = re.findall(r"(?m)^\| [^|]+ \| ([^|]+) \|", today)[2:]
    assert len(grounds) == 5
    for ground in grounds:
        for phrase in re.sub(r"\(.*?\)", "", ground).split(","):
            assert phrase.strip() in plain, phrase
