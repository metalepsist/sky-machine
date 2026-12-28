"""Helpers shared by the MCP and REST servers: reference texts, saved profiles, geocoding."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import urllib.parse
import urllib.request
from importlib import resources
from pathlib import Path
from typing import Any

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search?name={}&count=1&format=json"

#: The readings of the 27 lodges are not part of this repository. This variable names the folder with them.
SUKUYO_DIR_VARIABLE = "ASTRO_SUKUYO_DIR"

#: The files of that folder. A fixed list: add a new file here.
SUKUYO_READINGS = (
    "sukuyo-lodge-01-bo",
    "sukuyo-lodge-02-hitsu",
    "sukuyo-lodge-03-shi",
    "sukuyo-lodge-04-shin",
    "sukuyo-lodge-05-sei",
    "sukuyo-lodge-06-ki",
    "sukuyo-lodge-07-ryu",
    "sukuyo-lodge-08-sei",
    "sukuyo-lodge-09-cho",
    "sukuyo-lodge-10-yoku",
    "sukuyo-lodge-11-shin",
    "sukuyo-lodge-12-kaku",
    "sukuyo-lodge-13-ko",
    "sukuyo-lodge-14-tei",
    "sukuyo-lodge-15-bo",
    "sukuyo-lodge-16-shin",
    "sukuyo-lodge-17-bi",
    "sukuyo-lodge-18-ki",
    "sukuyo-lodge-19-to",
    "sukuyo-lodge-20-jo",
    "sukuyo-lodge-21-kyo",
    "sukuyo-lodge-22-ki",
    "sukuyo-lodge-23-shitsu",
    "sukuyo-lodge-24-heki",
    "sukuyo-lodge-25-kei",
    "sukuyo-lodge-26-ro",
    "sukuyo-lodge-27-i",
    "sukuyo-readings",
)

#: Sukuyo files that both servers may read besides the guide.
SUKUYO_FILES = (*SUKUYO_READINGS, "sukuyo-sources")


class ReadingNotInstalled(FileNotFoundError):
    """A sukuyo reading was asked for, and there is no folder with it."""


def reference_names() -> list[str]:
    """Names of the bundled interpretation references (file stems)."""
    folder = resources.files("sky_machine") / "references"
    return sorted(p.name[:-3] for p in folder.iterdir() if p.name.endswith(".md"))


def read_reference(name: str) -> str:
    """Text of ``references/<name>.md`` (raises ``FileNotFoundError`` if absent).

    The sukuyo readings come from the folder in ``ASTRO_SUKUYO_DIR`` (``ReadingNotInstalled`` without them).
    """
    if name not in SUKUYO_READINGS:
        return (resources.files("sky_machine") / "references" / f"{name}.md").read_text(encoding="utf-8")
    folder = os.environ.get(SUKUYO_DIR_VARIABLE, "").strip()
    why = f"{SUKUYO_DIR_VARIABLE} is not set"
    if folder:
        try:
            return (Path(folder).expanduser() / f"{name}.md").read_text(encoding="utf-8")
        except (FileNotFoundError, NotADirectoryError):
            why = f"the folder in {SUKUYO_DIR_VARIABLE} has no {name}.md"
    raise ReadingNotInstalled(
        f"The sukuyo reading '{name}' is not installed here ({why}). This is not an error of the engine: "
        "go on without it, as section 3 of the reference 'sukuyo' says."
    )


def load_profiles(path: str) -> dict[str, Any]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)  # type: ignore[no-any-return]


def save_profiles(path: str, profiles: dict[str, Any]) -> None:
    """Replace the file in one step, so an interrupted write cannot destroy the saved profiles."""
    path = os.path.realpath(path)
    fd, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".astro_profiles.")
    try:
        with open(fd, "w", encoding="utf-8") as f:
            json.dump(profiles, f, indent=2)
        if os.path.exists(path):
            shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def geocode(city: str, user_agent: str, timeout: float | None = None) -> dict[str, Any] | None:
    """First open-meteo match for ``city`` as ``{city, country, lat, lng, timezone}``, or None."""
    req = urllib.request.Request(
        _GEOCODE_URL.format(urllib.parse.quote(city)), headers={"User-Agent": user_agent}
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.loads(response.read().decode())
    if not data.get("results"):
        return None
    res = data["results"][0]
    return {
        "city": res.get("name"),
        "country": res.get("country"),
        "lat": res.get("latitude"),
        "lng": res.get("longitude"),
        "timezone": res.get("timezone"),
    }
