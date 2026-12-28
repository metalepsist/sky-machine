"""The sukuyo readings live outside this repository: the guide to them, with and without the folder.

What the readings say is tested where they are kept. The checks marked ``installed`` read the folder in
``ASTRO_SUKUYO_DIR`` and are skipped without it.
"""

import os
import re
from importlib import resources
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest

from sky_machine.cli import main
from sky_machine.server.common import (
    SUKUYO_DIR_VARIABLE,
    SUKUYO_FILES,
    SUKUYO_READINGS,
    ReadingNotInstalled,
    read_reference,
    reference_names,
)
from sky_machine.sukuyo.data import LODGES, TEMPERAMENTS

ROOT = Path(__file__).parents[1]
LODGE_FILES = [name for name in SUKUYO_READINGS if name.startswith("sukuyo-lodge-")]
GUIDE = read_reference("sukuyo")
SKILL = (ROOT / "sky-machine" / "SKILL.md").read_text(encoding="utf-8")
FORM = GUIDE.split("### The form of a character reading\n")[1].split("\n## 4. ")[0]
BAD_NAMES = (
    "sukuyo-lodge-05-shin",
    "sukuyo-lodge-02-hitsu.md",
    "sukuyo-lodge-",
    "../references/sukuyo-lodge-02-hitsu",
    "./sukuyo-lodge-02-hitsu",
    "/etc/hosts",
    "../server/common",
)
installed = pytest.mark.skipif(
    not os.environ.get(SUKUYO_DIR_VARIABLE, "").strip(), reason=f"{SUKUYO_DIR_VARIABLE} is not set"
)


@pytest.fixture
def tools(rest_app: Any) -> tuple[Any, Any]:
    """The MCP tool and a REST client."""
    pytest.importorskip("mcp")
    from fastapi.testclient import TestClient

    from sky_machine.server.mcp_server import get_astrology_reference

    return get_astrology_reference, TestClient(rest_app)


# ── the repository ──


def test_no_reading_is_in_the_package_or_the_skill() -> None:
    assert not set(SUKUYO_READINGS) & set(reference_names())
    assert "sukuyo" in reference_names() and "sukuyo-sources" in reference_names()
    assert not [path for path in ROOT.glob("s*/**/*.md") if path.stem in SUKUYO_READINGS]


def test_the_guide_names_every_lodge_file_and_no_other() -> None:
    named = re.findall(r"(\S) `(sukuyo-lodge-[\w-]+)\.md`", GUIDE)
    assert sorted(name for _, name in named) == LODGE_FILES and len(LODGE_FILES) == len(LODGES)
    for han, name in named:
        number, sound = name.removeprefix("sukuyo-lodge-").split("-")
        assert LODGES[int(number) - 1][:2] == (han, sound.capitalize())
    assert "`sukuyo-readings.md`" in GUIDE
    assert (resources.files("sky_machine") / "references" / "sukuyo-sources.md").is_file()


def test_the_guide_and_the_skill_say_what_to_do_without_the_readings() -> None:
    rules = GUIDE.split("**Without the readings**")[1].split("\n\n")[0]
    for rule in ("One person:", "Two people:", "does not apply", "from memory"):
        assert rule in rules
    assert SUKUYO_DIR_VARIABLE in GUIDE and "--reference NAME" in GUIDE
    assert '"Without the readings"' in SKILL and "--reference NAME" in SKILL


def test_the_guide_keeps_its_rules() -> None:
    people = GUIDE.split("### People of the same lodge\n")[1].split("\n## ")[0]
    for rule in (
        "**Never evidence.**",
        "**No reading of real people.**",
        "**Nobody from memory.**",
        "leave the people out unless the user asks",
        "can differ by medium or edition",
        "**Character reading:** names only",
    ):
        assert rule in people
    for han, ko, *_ in TEMPERAMENTS:
        assert f"{ko}({han})" in FORM
    assert "`위숙(危) / 경조(輕躁)`, and for 胃 `위숙(胃)` and nothing more" in FORM
    assert "Only `warnings` come before it" in FORM
    assert "**말하지 않는다 is binding, in other words too.**" in FORM
    assert "- **胃: no class.**" in GUIDE and "Never carry it to another lodge" in GUIDE
    assert "The form of a character reading" in SKILL


def test_no_older_rule_asks_for_what_the_form_leaves_out() -> None:
    for old in (
        "say it first",
        "say both.**",
        "먼저 밝힌다",
        "둘 다 밝힌다",
        "near the start",
        "a line or two on",
    ):
        assert not any(old in text for text in (GUIDE, SKILL, read_reference("sukuyo-sources"))), old


# ── without the folder ──


@pytest.mark.parametrize("value", [None, "", "  "])
def test_without_the_folder_a_reading_is_skipped(
    value: str | None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tools: Any
) -> None:
    if value is None:
        monkeypatch.delenv(SUKUYO_DIR_VARIABLE, raising=False)
    else:
        monkeypatch.setenv(SUKUYO_DIR_VARIABLE, value)
    mcp, rest = tools
    for name in SUKUYO_READINGS:
        with pytest.raises(ReadingNotInstalled, match="not installed here .*is not set"):
            read_reference(name)
    name = LODGE_FILES[0]
    assert mcp(name).startswith(f"The sukuyo reading '{name}' is not installed here")
    answer = rest.get(f"/reference/{name}")
    assert answer.status_code == 404 and "is not installed here" in answer.json()["detail"]
    assert main(["--reference", name]) == 0
    out, err = capsys.readouterr()
    assert "is not installed here" in out and err == ""
    # The other references do not depend on the folder.
    assert mcp("sukuyo") == GUIDE and rest.get("/reference/sukuyo").json() == {"content": GUIDE}


# ── with a folder ──


def test_a_reading_comes_from_the_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tools: Any
) -> None:
    mcp, rest = tools
    first, second = LODGE_FILES[:2]
    (tmp_path / f"{first}.md").write_text("# 시험\n", encoding="utf-8")
    (tmp_path / "sukuyo.md").write_text("not the guide\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path.parent))
    for folder in (str(tmp_path), f"~/{tmp_path.name}"):
        monkeypatch.setenv(SUKUYO_DIR_VARIABLE, folder)
        assert read_reference(first) == mcp(first) == "# 시험\n"
        assert rest.get(f"/reference/{first}").json() == {"content": "# 시험\n"}
        assert main(["--reference", f"{first}.md"]) == 0
        assert capsys.readouterr().out.startswith("# 시험\n")
    # A file that is missing there is skipped too, and the folder never replaces a bundled reference.
    assert f"has no {second}.md" in mcp(second)
    assert rest.get(f"/reference/{second}").status_code == 404
    assert read_reference("sukuyo") == GUIDE
    monkeypatch.setenv(SUKUYO_DIR_VARIABLE, str(tmp_path / "nowhere"))
    assert "is not installed here" in mcp(first)


def test_only_listed_names_are_read(tools: Any, capsys: pytest.CaptureFixture[str]) -> None:
    mcp, rest = tools
    for bad in BAD_NAMES:
        assert mcp(bad).startswith("Error: Reference for ")
        assert rest.get(f"/reference/{quote(bad, safe='')}").status_code in (400, 404)
    for bad in ("tarot", "../server/common", "/etc/hosts", ""):
        assert main(["--reference", bad]) == 2
        assert capsys.readouterr().err.startswith(f"sky-machine: error: no reference '{bad}'")


@installed
def test_the_installed_folder_is_complete_and_both_servers_read_it(tools: Any) -> None:
    mcp, rest = tools
    for name in SUKUYO_FILES:
        text = read_reference(name)
        assert text.startswith("# ") and mcp(name) == text
        assert rest.get(f"/reference/{name}").json() == {"content": text}
    for (han, _, ko), name in zip(LODGES, LODGE_FILES, strict=True):
        assert read_reference(name).startswith(f"# {ko}숙 {han}宿 ")
    assert "**A model answer**, for 柳:" in read_reference("sukuyo-readings")
