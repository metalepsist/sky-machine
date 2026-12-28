"""The page docs/sukuyo.html, edited by hand: complete, in step with the references, and a single file."""

import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import pytest

from sky_machine.sukuyo.data import DISTANCES, LODGES, RELATIONS, TEMPERAMENTS
from sky_machine.sukuyo.relationships import distance, relation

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


def link_name(name: str) -> str:
    return f"{heading(name).split(' / ')[0].split('(')[0]}({lodge(name)})"


def articles(html: str) -> dict[str, str]:
    return dict(re.findall(r'(?s)<article id="([^"]+)"[^>]*>(.*?)</article>', html))


MAIN = PAGE.split("<main>")[1].split("</main>")[0]
ARTICLES = articles(MAIN)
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
        "현대 일본 숙요의 해석이고, 『숙요경』에서는 찾지 못했습니다",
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
    hidden = [attrs.get("id") for _, attrs in tags() if "hidden" in attrs]
    assert hidden == ["toggle"]  # the button does nothing without the script, which shows it


def test_the_page_says_what_sukuyo_is_not() -> None:
    footer = plain(PAGE.split("<footer")[1].split("</footer>")[0])
    assert "실제 달의 위치가 아닙니다" in footer and "숙이 같을 뿐입니다" in footer


def test_the_readme_points_to_the_page() -> None:
    assert "(docs/sukuyo.html)" in (ROOT / "README.md").read_text(encoding="utf-8")
