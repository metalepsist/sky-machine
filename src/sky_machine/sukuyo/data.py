"""Sukuyo tables, in Japanese characters. Lodges are numbered 0-26 from 昴; the ox lodge 牛 is not used."""

from __future__ import annotations

from typing import Any

SUKUYO_SYSTEM = "Sukuyo (宿曜), 27 lodges by the Japanese old calendar"

#: (character, Japanese reading, Korean reading). Several readings are alike, so always show the character.
LODGES: list[tuple[str, str, str]] = [
    ("昴", "Bo", "묘"),
    ("畢", "Hitsu", "필"),
    ("觜", "Shi", "자"),
    ("参", "Shin", "삼"),
    ("井", "Sei", "정"),
    ("鬼", "Ki", "귀"),
    ("柳", "Ryu", "유"),
    ("星", "Sei", "성"),
    ("張", "Cho", "장"),
    ("翼", "Yoku", "익"),
    ("軫", "Shin", "진"),
    ("角", "Kaku", "각"),
    ("亢", "Ko", "항"),
    ("氐", "Tei", "저"),
    ("房", "Bo", "방"),
    ("心", "Shin", "심"),
    ("尾", "Bi", "미"),
    ("箕", "Ki", "기"),
    ("斗", "To", "두"),
    ("女", "Jo", "여"),
    ("虚", "Kyo", "허"),
    ("危", "Ki", "위"),
    ("室", "Shitsu", "실"),
    ("壁", "Heki", "벽"),
    ("奎", "Kei", "규"),
    ("婁", "Ro", "누"),
    ("胃", "I", "위"),
]


def lodge_dict(number: int) -> dict[str, Any]:
    han, ja, ko = LODGES[number]
    return {"han": han, "ko": f"{ko}숙", "ja": f"{ja}-shuku"}


#: Lodge of day 1 of lunar months 1-12 (NAOJ, Koyomi Wiki, "二十八宿").
FIRST_DAY_LODGES = "室奎胃畢参鬼張角氐心斗虚"

#: The seven temperaments of the Xiuyao jing, first scroll: (Chinese, Korean, meaning, lodges).
TEMPERAMENTS: list[tuple[str, str, str, str]] = [
    ("安重", "안중", "steady and weighty", "畢翼斗壁"),
    ("和善", "화선", "gentle and kind", "觜角房奎"),
    ("毒害", "독해", "fierce and unyielding", "参柳心尾"),
    ("急速", "급속", "quick and energetic", "鬼軫胃婁"),
    ("猛惡", "맹악", "forceful", "星張箕室"),
    ("輕躁", "경조", "light and mobile, or else plain and even", "井亢女虚危"),
    ("剛柔", "강유", "firm and mild at once", "昴氐"),
]

#: The nine seats counted from one's own lodge, 業 and 胎 taking the place of 命: character → (Japanese, Korean, meaning).
SEATS: dict[str, tuple[str, str, str]] = {
    "命": ("mei", "명", "life, one's own lodge"),
    "業": ("go", "업", "deed, the 10th lodge"),
    "胎": ("tai", "태", "womb, the 19th lodge"),
    "栄": ("ei", "영", "flourishing"),
    "衰": ("sui", "쇠", "decline"),
    "安": ("an", "안", "ease"),
    "危": ("ki", "위", "risk"),
    "成": ("sei", "성", "completion"),
    "壊": ("kai", "괴", "breaking"),
    "友": ("yu", "우", "friend"),
    "親": ("shin", "친", "close one"),
}
#: The seats of the 27 lodges in order, one's own lodge first (三九秘宿).
SEAT_ORDER = "命栄衰安危成壊友親業栄衰安危成壊友親胎栄衰安危成壊友親"
#: Seats that the Xiuyao jing calls good for making friends; it calls all the others bad.
CLASSIC_GOOD = "栄安成友親"

#: Seat → modern name of the pair: (Chinese, romaji, Korean, meaning).
RELATIONS: dict[str, tuple[str, str, str, str]] = {
    **dict.fromkeys("命", ("命", "mei", "명", "two people of the same lodge, alike")),
    **dict.fromkeys("業胎", ("業胎", "gotai", "업태", "a bond felt as deep or familiar")),
    **dict.fromkeys("栄親", ("栄親", "eishin", "영친", "mutual support and growth")),
    **dict.fromkeys("友衰", ("友衰", "yusui", "우쇠", "easy and affectionate, one side may tire")),
    **dict.fromkeys("安壊", ("安壊", "ankai", "안괴", "strong pull that can also unsettle")),
    **dict.fromkeys("危成", ("危成", "kisei", "위성", "different people who stimulate and rub each other")),
}
#: Modern distance bands: (most steps apart, name, Japanese, Korean). Nine steps are 業 or 胎 and have no band.
DISTANCES: list[tuple[int, str, str, str]] = [
    (4, "near", "近距離", "근거리"),
    (8, "middle", "中距離", "중거리"),
    (13, "far", "遠距離", "원거리"),
]

CLASSIC_SOURCE = (
    "Xiuyao jing (宿曜經, 8th century), first scroll, on the 'three nines' (三九秘宿): the nine seats, looking from "
    "both sides, and 栄安成友親 as good to befriend, the rest not"
)
MODERN_SOURCE = (
    "modern Japanese sukuyo: the names of the six pairs and the near, middle and far distance were not found in "
    "the text of the Xiuyao jing"
)
