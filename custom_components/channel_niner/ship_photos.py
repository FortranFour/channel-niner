"""Finding a photograph of the right ship on Wikimedia Commons.

Commons files ships under "Category:IMO 1234567". That number is typed in by the
crew and can be wrong, and ships are renamed, so a photograph is only used if the
name agrees as well. Nothing here depends on Home Assistant.
"""

from __future__ import annotations

from html import unescape
import re
from typing import Any

from .flights import number, text

COMMONS = "https://commons.wikimedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
IMAGE_HOST = re.compile(r"^https://(upload|thumb)\.wikimedia\.org/")
PAGE_HOST = re.compile(r"^https://commons\.wikimedia\.org/")
WIDTH = 500  # One of the sizes Wikimedia keeps ready.

BASE = {"action": "query", "format": "json", "formatversion": "2"}
FILE_FACTS = {
    "prop": "imageinfo",
    "iiprop": "url|size|mime|extmetadata",
    "iiurlwidth": str(WIDTH),
    "iiextmetadatafilter": "Artist|LicenseShortName|DateTimeOriginal",
    "iiextmetadatalanguage": "en",
}
TITLES = re.compile(
    r"^(USNS|USS|USCGC|USCG|NOAAS|NOAA|HMS|HMCS|FSV|M/?V|M/?Y|M/?T|M/?S|S/?S|R/?V|S/?Y|RMS)\s+"
)
# Not what one would see from shore.
UNLIKE = re.compile(
    r"\b(CoA|coat of arms|logo|emblem|crest|model|render(ing)?|plan|map|chart|diagram|drawing|painting|interior"
    r"|cabin|stateroom|restaurant|atrium|theat(er|re)|casino|lounge|galley|bridge|engine|pool|menu|plaque|bell"
    r"|lifeboat|crew|sailors|ceremony|keel|christening)\b",
    re.IGNORECASE,
)


def valid_imo(value: Any) -> int | None:
    """An IMO number whose check digit is right."""
    found = number(value)
    digits = str(int(found)) if found else ""
    if len(digits) != 7:
        return None
    total = sum(int(digit) * weight for digit, weight in zip(digits, range(7, 1, -1), strict=False))
    return int(digits) if total % 10 == int(digits[6]) else None


def name_key(name: str) -> str:
    """A name without rank, spaces, or what is in brackets after it."""
    plain = re.sub(r"\s*\([^)]*\)\s*$", "", name).upper().strip()
    return re.sub(r"[^A-Z0-9]", "", TITLES.sub("", plain))


def same_ship(one: str, other: str) -> bool:
    """Whether two names are of the same ship. Long ones may have more in front."""
    a, b = name_key(one), name_key(other)
    if not a or not b:
        return False
    return a == b or (len(a) >= 8 and b.endswith(a)) or (len(b) >= 8 and a.endswith(b))


def _pages(body: Any) -> list[dict[str, Any]]:
    query = body.get("query") if isinstance(body, dict) else None
    pages = query.get("pages") if isinstance(query, dict) else None
    return [page for page in pages if isinstance(page, dict)] if isinstance(pages, list) else []


def ask_ship(imo: int) -> dict[str, str]:
    """Asks what is filed under an IMO number."""
    return {
        **BASE,
        "generator": "categorymembers",
        "gcmtitle": f"Category:IMO {imo}",
        "gcmtype": "subcat",
        "gcmlimit": "20",
        "prop": "pageprops",
        "ppprop": "wikibase_item",
    }


def read_ship_category(body: Any, name: str) -> tuple[str, str] | None:
    """The category of the ship of this name, and its Wikidata item if any."""
    for page in _pages(body):
        title = text(page.get("title"))
        if title.startswith("Category:") and same_ship(name, title[9:]):
            item = text((page.get("pageprops") or {}).get("wikibase_item"))
            return title, item if re.fullmatch(r"Q\d+", item) else ""
    return None


def ask_main_image(item: str) -> dict[str, str]:
    """Asks for the picture chosen to stand for the ship."""
    return {"action": "wbgetclaims", "entity": item, "property": "P18", "format": "json"}


def read_main_image(body: Any) -> str:
    """Its file name."""
    try:
        return text(body["claims"]["P18"][0]["mainsnak"]["datavalue"]["value"])
    except (KeyError, IndexError, TypeError):
        return ""


def ask_file(name: str) -> dict[str, str]:
    """Asks about one file."""
    return {**BASE, "titles": f"File:{name}", **FILE_FACTS}


def ask_files(category: str) -> dict[str, str]:
    """Asks about the files in a category."""
    return {
        **BASE,
        "generator": "categorymembers",
        "gcmtitle": category,
        "gcmtype": "file",
        "gcmlimit": "50",
        **FILE_FACTS,
    }


def _plain(value: Any) -> str:
    raw = value.get("value") if isinstance(value, dict) else ""
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", " ", str(raw or "")))).strip()


def _read_file(page: dict[str, Any]) -> dict[str, str] | None:
    listed = page.get("imageinfo")
    facts = listed[0] if isinstance(listed, list) and listed else None
    if not isinstance(facts, dict) or facts.get("mime") not in ("image/jpeg", "image/png"):
        return None
    image, link = text(facts.get("thumburl")), text(facts.get("descriptionurl"))
    if not IMAGE_HOST.match(image) or not PAGE_HOST.match(link):
        return None
    more = facts.get("extmetadata") or {}
    year = re.search(r"\b(18|19|20)\d\d\b", _plain(more.get("DateTimeOriginal")))
    return {
        "image": image,
        "link": link,
        "title": re.sub(r"\.\w+$", "", text(page.get("title")).removeprefix("File:"))[:120],
        "photographer": _plain(more.get("Artist"))[:60],
        "license": _plain(more.get("LicenseShortName"))[:40],
        "year": year.group() if year else "",
    }


def read_photo(body: Any) -> dict[str, str] | None:
    """One file, ready to show."""
    return next((photo for page in _pages(body) if (photo := _read_file(page))), None)


def pick_photo(body: Any, name: str) -> dict[str, str] | None:
    """The best of many: titled with the ship's name, wide, and recent."""
    wanted = name_key(name)
    best: tuple[int, str] | None = None
    chosen = None
    for page in _pages(body):
        photo = _read_file(page)
        if photo is None or UNLIKE.search(photo["title"]):
            continue
        facts = page["imageinfo"][0]
        if facts.get("mime") != "image/jpeg" or (facts.get("width") or 0) <= (facts.get("height") or 0):
            continue
        # Tugs are often filed under pictures of the ships they tow.
        at = re.sub(r"[^A-Z0-9]", "", photo["title"].upper()).find(wanted)
        if not 0 <= at <= 16:
            continue
        rank = (-(at // 4), photo["year"])
        if best is None or rank > best:
            best, chosen = rank, photo
    return chosen
