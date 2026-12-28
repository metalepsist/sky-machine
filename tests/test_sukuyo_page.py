"""The page docs/sukuyo.html, edited by hand: complete, in step with the references, and a single file."""

import json
import re
import shutil
import subprocess
from collections import Counter
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

from sky_machine.sukuyo.calendar import MONTHS
from sky_machine.sukuyo.chart import SukuyoBirth, lodge_number
from sky_machine.sukuyo.data import DISTANCES, LODGES, RELATIONS, SEATS, TEMPERAMENTS
from sky_machine.sukuyo.lunar_table import OTHER_NUMBERS_2033, OTHER_STARTS
from sky_machine.sukuyo.relationships import distance, relation, seat

from .test_sukuyo_people import people
from .test_sukuyo_sources import FILES, lodge, temperament

ROOT = Path(__file__).parents[1]
PAGE = (ROOT / "docs" / "sukuyo.html").read_text(encoding="utf-8")
CLASSES = {title: f"{ko}({title})" for title, ko, *_ in TEMPERAMENTS}


def plain(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def page_id(name: str) -> str:
    return name.removeprefix("sukuyo-")


def heading(name: str) -> str:
    """The lodge and its class as a character reading writes them (sukuyo.md, section 3)."""
    han = lodge(name)
    ko = {"柳": "류숙", "危": "위숙(危)", "胃": "위숙(胃)"}.get(han, f"{LODGES[FILES.index(name)][2]}숙")
    title = temperament(name)
    return f"{ko} / {CLASSES[title]}" if title else ko


def test_the_title_is_in_japanese_with_korean_below() -> None:
    assert "<title>月の宿曜 | 달의 숙요</title>" in PAGE
    assert re.search(r'<h1 lang="ja">月の宿曜</h1>\s*<p class="soft subtitle">달의 숙요</p>', PAGE)


def link_name(name: str) -> str:
    return f"{heading(name).split(' / ')[0].split('(')[0]}({lodge(name)})"


def articles(html: str) -> dict[str, str]:
    return dict(re.findall(r'(?s)<article id="([^"]+)"[^>]*>(.*?)</article>', html))


MAIN = PAGE.split("<main>")[1].split("</main>")[0]
ARTICLES = articles(MAIN)
FINDER = PAGE.split('<section class="finder"')[1].split("</section>")[0]
CALC = PAGE.split('<script id="calc">')[1].split("</script>")[0]
#: The days for which the page takes a date.
FIRST, LAST = date(1900, 1, 1), date(2100, 12, 31)
PAIRS = PAGE.split('<section class="pairs"')[1].split("</section>")[0]


class Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


def tags() -> list[tuple[str, dict[str, str | None]]]:
    parser = Tags()
    parser.feed(PAGE)
    return parser.tags


def test_all_27_lodges_are_there_once_and_in_order() -> None:
    assert re.findall(r'<article id="([^"]+)"', MAIN) == [page_id(name) for name in FILES]
    picker = PAGE.split('<nav class="pick lodges"')[1].split("</nav>")[0]
    links = re.findall(r'(?s)<a href="#([^"]+)">(.*?)</a>', picker)
    names = [(page_id(name), f"{lodge(name)} {link_name(name).split('(')[0]}") for name in FILES]
    assert [(target, plain(text)) for target, text in links] == names


@pytest.mark.parametrize("name", FILES)
def test_a_reading_has_its_name_class_and_three_paragraphs(name: str) -> None:
    article = ARTICLES[page_id(name)]
    assert [plain(title) for title in re.findall(r"(?s)<h2>(.*?)</h2>", article)] == [heading(name)]
    assert plain(article.split("</header>")[0]).startswith(lodge(name))
    paragraphs = [plain(text) for text in re.findall(r"(?s)<p>(.*?)</p>", article)]
    assert len(paragraphs) == 3 and all(paragraphs)


@pytest.mark.parametrize("name", FILES)
def test_the_people_are_those_of_the_lodge_file(name: str) -> None:
    rows = {row[0]: row for row in people(name)}
    article = ARTICLES[page_id(name)]
    assert re.findall(r"<dt>(.*?)</dt>", article) == ["실존 인물", "픽셔널 캐릭터"]
    real, fictional = (plain(text) for text in re.findall(r"(?s)<dd>(.*?)</dd>", article))
    assert all(rows[person][3] == "실존" for person in real.split(", "))
    for entry in re.split(r", (?=『)", fictional):
        match = re.fullmatch(r"(『.+?』)의 (.+)", entry)
        assert match, entry
        row = rows[match[2]]
        assert row[3] == "픽션" and row[4].startswith(f"{match[1]} (")


@pytest.mark.parametrize("name", FILES)
def test_previous_and_next_go_round_in_order(name: str) -> None:
    number = FILES.index(name)
    before, after = FILES[number - 1], FILES[(number + 1) % len(FILES)]
    links = re.findall(r'(?s)<a rel="(\w+)" href="#([^"]+)">(.*?)</a>', ARTICLES[page_id(name)])
    assert [(rel, target, plain(text)) for rel, target, text in links] == [
        ("prev", page_id(before), f"이전 {link_name(before)}"),
        ("next", page_id(after), f"다음 {link_name(after)}"),
    ]


def test_the_table_of_classes_matches_and_leaves_one_lodge_unsettled() -> None:
    table = {}
    for head, cell in re.findall(r'(?s)<th scope="row">(.*?)<small>.*?</th>\s*<td>(.*?)</td>', PAGE):
        links = re.findall(r'(?s)<a href="#([^"]+)">(.*?)</a>', cell)
        table[plain(head)] = [(target, plain(text)) for target, text in links]
    wanted: dict[str, list[tuple[str, str]]] = {label: [] for label in [*CLASSES.values(), "정하지 않음"]}
    for name in FILES:
        title = temperament(name)
        wanted[CLASSES[title] if title else "정하지 않음"].append((page_id(name), link_name(name)))
    assert table == wanted
    assert table["정하지 않음"] == [("lodge-27-i", "위숙(胃)")]


def test_the_relations_and_their_steps_match_the_engine_for_every_pair() -> None:
    shown = {}
    for target, article in articles(PAIRS).items():
        match = re.match(r"(.+)\((.+)\): .+", plain(article.split("<h3>")[1].split("</h3>")[0]))
        assert match
        steps = re.findall(r"(근거리|중거리|원거리|거리 없음) <small>(\d+)칸</small>", article)
        shown[target.removeprefix("pair-"), match[2], match[1]] = {int(n): band for band, n in steps}
    counted: dict[tuple[str, str, str], dict[int, str]] = {}
    for a in range(len(LODGES)):
        for b in range(len(LODGES)):
            pair, apart = relation(a, b), distance(a, b)
            band = apart["band"]["ko"] if apart["band"] else "거리 없음"
            counted.setdefault((pair["ja"], pair["han"], pair["ko"]), {})[apart["steps"]] = band
    assert shown == counted and len(shown) == 6


def test_every_relation_can_be_picked_and_has_a_text_for_each_distance() -> None:
    links = re.findall(r'(?s)<a href="#([^"]+)">(.*?)</a>', PAIRS)
    names = {f"pair-{ja}": f"{han} {ko}" for han, ja, ko, _ in RELATIONS.values()}
    assert {target: plain(text) for target, text in links} == names
    assert [target for target, _ in links] == list(articles(PAIRS))
    bands = [ko for *_, ko in DISTANCES]
    for target, article in articles(PAIRS).items():
        found = [plain(name).split()[0] for name in re.findall(r"(?s)<dt>(.*?)</dt>", article)]
        texts = [plain(text) for text in re.findall(r"(?s)<dd>(.*?)</dd>", article)]
        assert found == ([] if target in ("pair-mei", "pair-gotai") else bands)
        assert len(texts) == len(found) and all(texts)


def test_the_relations_are_marked_as_modern_and_as_no_verdict() -> None:
    text = plain(PAIRS)
    for said in (
        "사는 곳의 거리가 아닙니다",
        "현대 숙요의 해석이고, 『숙요경』에서는 찾지 못했습니다",
        "결말을 정하지 않습니다",
        "시험한 연구도 찾지 못했습니다",
    ):
        assert said in text
    assert not re.search(r"\d+ ?[점%]|순위|최고|최악", text)


def test_the_page_opens_as_one_file_without_any_request() -> None:
    ids = Counter(attrs["id"] for _, attrs in tags() if "id" in attrs)
    assert max(ids.values()) == 1
    for tag, attrs in tags():
        assert tag not in {"img", "iframe", "object", "embed", "video", "audio", "source", "base", "form"}
        assert not attrs.keys() & {"src", "srcset", "action", "data", "poster", "ping", "style", "http-equiv"}
        if tag == "link":
            assert attrs == {"rel": "icon", "href": "data:,"}  # keeps browsers from asking for a favicon
        elif "href" in attrs:
            assert tag == "a" and (attrs["href"] or "")[:1] == "#" and (attrs["href"] or "")[1:] in ids
    calls = (
        r"//[\w-]+\.|https?:|url\(|@import|\bimport\b|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|EventSource"
    )
    assert not re.search(calls, PAGE)


def test_every_reading_shows_without_the_script() -> None:
    outside = PAGE.replace(FINDER, "")
    assert re.findall(r"<(\w+)[^>]* hidden>", outside.split("<script")[0]) == ["button"]  # 모두 펼치기
    assert FINDER.startswith(' id="finder" aria-label="생일로 찾기" hidden>')
    assert "아래에 모든 풀이가 보입니다" in PAGE.split("<noscript>")[1].split("</noscript>")[0]


# ── the birthday ──
def test_the_table_in_the_page_is_the_calendar_of_the_engine() -> None:
    code = "".join(re.findall(r"'(\w+)'", CALC.split("const MONTHS = [")[1].split("]")[0]))
    start, months = FIRST, []
    for letter in code:
        number = ord(letter.lower()) - ord("a")
        length = 30 if number >= 12 else 29
        months.append((start, number % 12 + 1, length, letter.isupper()))
        start += timedelta(days=length)
    assert months == [(m.start, m.month, m.length, m.leap) for m in MONTHS if FIRST <= m.start <= LAST]
    assert start > LAST
    first = re.findall(r"\d+", CALC.split("const FIRST = [")[1].split("]")[0])
    assert [int(n) for n in first] == [lodge_number(month, 1) for month in range(1, 13)]
    numbers = re.findall(r"'([\d-]+)': (\d+)", CALC.split("OTHER_NUMBERS = {")[1].split("}")[0])
    assert {day: int(n) for day, n in numbers} == OTHER_NUMBERS_2033
    starts = re.findall(r"'([\d-]+)': '([\d-]+)'", CALC.split("OTHER_STARTS = {")[1].split("}")[0])
    assert dict(starts) == {ours: theirs for ours, (theirs, _) in OTHER_STARTS.items() if ours >= "1900"}


def run(script: str) -> Any:
    """Run the calculation of the page itself; Node is not needed for anything else here."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed")
    done = subprocess.run([node, "-"], input=CALC + script, capture_output=True, encoding="utf-8", check=True)
    return json.loads(done.stdout)


def test_the_page_gives_the_lodge_of_the_engine_on_every_day() -> None:
    found = run("""
        const out = [];
        for (let day = sukuyo.toDay(1900, 1, 1); day <= sukuyo.toDay(2100, 12, 31); day++) {
          const { lodge, others } = sukuyo.ofDay(day);
          out.push([lodge, others.map((o) => [o.rule, o.lodge])]);
        }
        console.log(JSON.stringify(out));
    """)
    han = [name for name, *_ in LODGES]
    assert len(found) == (LAST - FIRST).days + 1 == 73414
    for days, (lodge_found, others) in enumerate(found):
        birth = SukuyoBirth(FIRST + timedelta(days=days), (FIRST + timedelta(days=days),), None, False)
        warnings = [[w["rule"], han.index(w["other_lodge"]["han"])] for w in birth.warnings()]
        assert (lodge_found, others) == (birth.lodge, warnings), birth.day


def test_the_page_gives_the_relation_of_the_engine_for_every_pair() -> None:
    found = run("""
        const all = [...Array(27).keys()];
        console.log(JSON.stringify(all.map((a) => all.map((b) => sukuyo.relation(a, b)))));
    """)
    names = [name for _, name, *_ in DISTANCES]
    for a in range(27):
        for b in range(27):
            apart = distance(a, b)
            band = names.index(apart["band"]["name"]) if apart["band"] else None
            assert found[a][b] == {"pair": relation(a, b)["ja"], "steps": apart["steps"], "band": band}


def test_the_page_counts_the_seat_of_the_day_like_the_engine() -> None:
    found = run("""
        const all = [...Array(27).keys()];
        const seats = all.map((a) => all.map((b) => sukuyo.seat(a, b)));
        const day = sukuyo.ofDay(sukuyo.toDay(2026, 12, 28)).lodge;
        console.log(JSON.stringify({ seats, day }));
    """)
    for a in range(27):
        for b in range(27):
            ours = seat(a, b)
            wanted = {"count": ours["count"], "seat": ours["ja"], "round": (ours["count"] - 1) // 9}
            assert found["seats"][a][b] == wanted
    han = [name for name, *_ in LODGES]
    assert han[found["day"]] == "軫"
    assert found["seats"][han.index("柳")][found["day"]] == {"count": 5, "seat": "ki", "round": 0}
    assert found["seats"][han.index("畢")][found["day"]] == {"count": 10, "seat": "go", "round": 1}


def test_every_seat_of_the_day_has_its_text_and_none_frightens() -> None:
    panel = FINDER.split('id="panel-today"')[1].split('role="tabpanel"')[0]
    texts = dict(re.findall(r'(?s)<div data-seat="(\w+)" data-name="[^"]+" hidden>(.*?)</div>', panel))
    names = dict(re.findall(r'data-seat="(\w+)" data-name="([^"]+)"', panel))
    assert (
        names == {ja: f"{ko}({han})" for han, (ja, ko, _) in SEATS.items()} and texts.keys() == names.keys()
    )
    for text in texts.values():
        said = [plain(p) for p in re.findall(r"(?s)<p>(.*?)</p>", text)]
        assert len(said) == 2 and "옛글" in said[0] and said[0].endswith("읽습니다.")
        assert not re.search(r"사고|병이|다칠|손해|조심|위험|불길|행운|점수|별점|미루", " ".join(said))
    assert [n for n in re.findall(r'data-round="(\d)"', panel)] == ["0", "1", "2"]
    assert (
        "『숙요경』의 삼구비숙(三九秘宿) 대목에서 왔고" in panel and "이 풀이에 맞춰 바꾸지 마세요" in panel
    )


def test_the_company_has_a_text_for_every_relation_and_no_reading_of_a_person() -> None:
    panel = FINDER.split('id="panel-firm"')[1]
    texts = dict(re.findall(r'(?s)<div data-firm="(\w+)" hidden>\s*<h2>(.*?): .*?</h2>\s*<p>.+?</p>', panel))
    assert texts == {ja: f"{ko}({han})" for han, ja, ko, _ in RELATIONS.values()}
    assert re.findall(r'data-band="(\d)" hidden>[^<]+읽습니다\.<', panel) == ["0", "1", "2"]
    assert "놀이입니다. 옛 책에서 회사를 다룬 대목은 확인하지 못했습니다" in panel
    assert "#lodge-" not in panel


def test_only_real_dates_are_taken() -> None:
    dates = [
        (1900, 2, 29),
        (2000, 2, 29),
        (2023, 4, 31),
        (1990, 13, 1),
        (1990, 0, 1),
        (1990, 5, 7),
        (50, 1, 1),
    ]
    found = run(f"console.log(JSON.stringify({json.dumps(dates)}.map((d) => sukuyo.toDay(...d) !== null)));")
    assert found == [False, True, False, False, False, True, False]


def test_a_birthday_is_neither_kept_nor_sent() -> None:
    assert "저장하거나 보내지 않습니다" in plain(FINDER)
    assert not re.search(
        r"localStorage|sessionStorage|indexedDB|cookie|history\.|URLSearchParams|location\.search|serviceWorker",
        PAGE,
    )
    inputs = [attrs for tag, attrs in tags() if tag == "input"]
    assert inputs and all(attrs["autocomplete"] == "off" and "name" not in attrs for attrs in inputs)
    for attrs in inputs:
        assert f'<label for="{attrs["id"]}">' in FINDER
        assert attrs["inputmode"] == "numeric" and f"{attrs['id']}-error" in (attrs["aria-describedby"] or "")


def test_the_page_says_what_sukuyo_is_not() -> None:
    footer = plain(PAGE.split("<footer")[1].split("</footer>")[0])
    assert "실제 달의 위치가 아닙니다" in footer and "숙이 같을 뿐입니다" in footer


def test_the_readme_points_to_the_page() -> None:
    assert "(docs/sukuyo.html)" in (ROOT / "README.md").read_text(encoding="utf-8")
