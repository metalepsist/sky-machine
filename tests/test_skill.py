"""The skill folder: what Claude Code lists, and what SKILL.md points to."""

import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

from sky_machine import MODES, __version__, calculate_full_profile

SKILL_DIR = Path(__file__).parents[1] / "sky-machine"
TEXT = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
BIRTH = {"year": 1990, "month": 6, "day": 15, "hour": 14, "lat": 40.7, "lng": -74.0, "tz": "America/New_York"}


def test_listing_text_is_not_cut_off() -> None:
    """Claude Code truncates description + when_to_use at 1,536 characters."""
    match = re.search(r"description: >-\n(.*?)when_to_use: >-\n(.*?)allowed-tools", TEXT, re.S)
    assert match
    assert len(" ".join(" ".join(match.groups()).split())) <= 1536


def test_version_matches_the_package() -> None:
    assert f'version: "{__version__}"' in TEXT


def test_modes_and_files_exist() -> None:
    listed = set(re.findall(r'^- `"(\w+)"`(?!, `)', TEXT, re.M)) | set(re.findall(r'use mode `"(\w+)"', TEXT))
    assert len(listed) > 20
    assert listed <= set(MODES)
    names = set(re.findall(r"`([\w-]+\.md)\b", TEXT))
    assert "western.md" in names
    assert all((SKILL_DIR / "references" / name).is_file() for name in names - {"SKILL.md"})
    assert (SKILL_DIR / "assets/profile-template.md").is_file()


def test_script_runs_from_another_folder(tmp_path: Path) -> None:
    link = tmp_path / "sky-machine"
    link.symlink_to(SKILL_DIR, target_is_directory=True)
    run = subprocess.run(
        [sys.executable, "-S", str(link / "scripts/sky_machine.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert '"big_three"' in run.stdout


def test_unknown_mode_is_named() -> None:
    result = calculate_full_profile({**BIRTH, "mode": "tarot"})
    assert "'tarot'" in result["mode_error"]
    assert result["supported_modes"] == list(MODES)
    assert "western" in result["charts"]
    assert "mode_error" not in calculate_full_profile({**BIRTH, "mode": "natal"})


def test_counselling_mode_is_in_the_skill_and_its_reference() -> None:
    assert '"Counselling mode" in\n`consultation.md`' in TEXT
    parts = ("conclusion", "by when", "what to do", "what to avoid", "what would prove it wrong")
    assert ", ".join(parts) in TEXT
    guide = (SKILL_DIR / "references/consultation.md").read_text(encoding="utf-8")
    assert "\n## Counselling mode" in guide


def test_dates_of_the_counselling_example() -> None:
    """The invented reading in consultation.md quotes what the engine returns."""
    guide = (SKILL_DIR / "references/consultation.md").read_text(encoding="utf-8")
    example = guide.split("### Example (invented people)")[1].split("\n## ")[0]

    def firdaria(**birth: Any) -> dict[str, Any]:
        data = {**birth, "tz": "Europe/Lisbon", "mode": "firdaria", "target_date": "2026-09-01"}
        found: dict[str, Any] = calculate_full_profile(data)["firdaria"]
        assert found["warnings"] == []
        return found

    def written(day: str) -> str:
        there = date.fromisoformat(day)
        return f"{there.day} {there:%B %Y}"

    mina = firdaria(year=1987, month=5, day=20, hour=13, minute=30, lat=38.72, lng=-9.14)
    rui = firdaria(year=1979, month=11, day=8, hour=10, minute=15, lat=41.15, lng=-8.61)
    rows = []
    for who in (mina, rui):
        now, sub = who["current"], who["current"]["sub_period"]
        rows.append(
            (
                f"{now['lord']}, to {written(now['end'])}",
                f"{sub['lord']}, {written(sub['start'])} to {written(sub['end'])}",
            )
        )
    for ours, theirs in zip(*rows, strict=True):
        assert f"{ours} | {theirs} |" in example
    assert f"{mina['next']['lord']}, to {written(mina['next']['end'])}" in example
    assert (mina["current"]["natal_lord"]["house"], rui["current"]["sub_periods"][5]["lord"]) == (
        7,
        "Mercury",
    )
    starts = {written(s["start"]) for s in mina["current"]["sub_periods"]}
    assert {"1 September 2019", "28 March 2022"} <= starts


def test_no_engine_rule_gives_the_install_steps_of_the_readme() -> None:
    assert "**No engine, no calculation.**" in TEXT
    assert 'Follow "No engine here" in step 2.' in TEXT
    section = TEXT.split("**No engine here**")[1].split("Input JSON")[0]
    readme = (SKILL_DIR.parent / "README.md").read_text(encoding="utf-8")
    for command in ("mkdir -p ~/.claude/skills", 'ln -s "$(pwd)/sky-machine" ~/.claude/skills/sky-machine'):
        assert command in section
        assert command in readme
    assert '"No engine here"' in TEXT.split("## If the engine errors")[1]


def test_no_reading_uses_a_name_the_user_did_not_give() -> None:
    rule = TEXT.split("## Output style")[1].split("\n\n")[1]
    assert rule.startswith("**Names.** In every reading") and "only if they told you" in rule
