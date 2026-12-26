"""Choosing a photograph of the right ship."""

import pytest

from custom_components.channel_niner.ship_photos import (
    pick_photo,
    read_main_image,
    read_photo,
    read_ship_category,
    same_ship,
    valid_imo,
)


def file(title, *, w=1600, h=900, mime="image/jpeg", date="2020-01-02", host="upload", **more):
    return {"title": f"File:{title}", "imageinfo": [{
        "width": w, "height": h, "mime": mime, "thumburl": f"https://{host}.wikimedia.org/a.jpg",
        "descriptionurl": "https://commons.wikimedia.org/wiki/File:A.jpg",
        "extmetadata": {"Artist": {"value": '<a href="//x">A &amp; B</a>'}, "LicenseShortName": {"value": "CC0"},
                        "DateTimeOriginal": {"value": f"Taken on {date}"}}, **more}]}


def pages(*items):
    return {"query": {"pages": list(items)}}


def test_check_digit():
    assert valid_imo(9074729) == 9074729  # The example the IMO itself gives.
    for wrong in (9074728, 907472, 90747290, 0, None, "9074729", True):
        assert valid_imo(wrong) is None


@pytest.mark.parametrize(("one", "other", "same"), [
    ("Example Star", "Example Star (ship, 2016)", True), ("USNS Sample", "USNS Sample (T-AO-1)", True),
    ("M/V Example", "Example (ship, 1990)", True), ("NOAAS Reuben Lasker", "NOAA R 228 Reuben Lasker (ship, 2012)", True),
    ("Raven", "Texas Responder (ship, 1993)", False), ("Star", "Morning Star (ship)", False), ("", "(ship)", False),
])
def test_names(one, other, same):
    assert same_ship(one, other) is same


def test_category():
    found = pages({"title": "Category:Old Name (ship, 1990)"},
                  {"title": "Category:New Name (ship, 1990)", "pageprops": {"wikibase_item": "Q12"}})
    assert read_ship_category(found, "New Name") == ("Category:New Name (ship, 1990)", "Q12")
    assert read_ship_category(found, "Third Name") is None
    assert read_ship_category({"batchcomplete": True}, "New Name") is None


def test_reading_a_file():
    photo = read_photo(pages(file("Example Star at sea.jpg", host="thumb")))
    assert photo == {"image": "https://thumb.wikimedia.org/a.jpg", "link": "https://commons.wikimedia.org/wiki/File:A.jpg",
                     "title": "Example Star at sea", "photographer": "A & B", "license": "CC0", "year": "2020"}
    assert read_photo(pages(file("x.jpg", thumburl="https://upload.wikimedia.org.evil.example/a.jpg"))) is None
    assert read_photo(pages(file("x.pdf", mime="application/pdf"))) is None
    assert read_photo(pages({"title": "File:x", "missing": True})) is None
    assert read_main_image({"claims": {"P18": [{"mainsnak": {"datavalue": {"value": "A.jpg"}}}]}}) == "A.jpg"
    assert read_main_image({"claims": {}}) == ""


def test_picking():
    best = pick_photo(pages(
        file("US Navy 080807 The aircraft carrier Something with Example Star.jpg", date="2024-01-01"),
        file("Example Star logo.jpg", date="2025-01-01"), file("Example Star tall.jpg", w=900, h=1600, date="2025-01-01"),
        file("Example Star in 2012.jpg", date="2012-01-01"), file("MS Example Star at sea.jpg", date="2021-01-01"),
        file("Example Star deck.png", mime="image/png")), "Example Star")
    assert best["title"] == "MS Example Star at sea"
    assert pick_photo(pages(file("Fleet week.jpg")), "Example Star") is None
