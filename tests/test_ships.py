"""Reading and describing ships. All of these are invented."""

from datetime import UTC, datetime

import pytest

from custom_components.channel_niner.ships import (
    destination,
    for_card,
    hearing,
    kind_of,
    neat,
    read_credits,
    read_ships,
    summarize_ships,
)

LAT, LON, NOW = 40.0, -70.0, 1_800_000_000.0


def ship(mmsi, north=0.0, east=0.0, sog=10.0, age=60, **more):
    seen = datetime.fromtimestamp(NOW - age, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [LON + east / 52.9, LAT + north / 69.0]},
        "properties": {"kind": "vessel", "mmsi": mmsi, "name": f"SHIP {mmsi}", "sog": sog,
                       "cog": 90, "type": 70, "length": 200, "seen": seen, **more},
    }


def read(*ships, reach=20):
    return read_ships({"features": list(ships)}, LAT, LON, reach, NOW)


def test_what_is_kept():
    found = read(
        ship(1, 5), ship(2, 2), ship(3, 30), ship(4, 1, age=1000), ship(5, 1, sog=0.4, age=1000),
        ship(6, 1, sog=0, age=9000), ship(7, 1, kind="aton"), ship(8, 1, seen="?"), ship(9, 3, sog=102.3),
        {}, None, {"geometry": {"coordinates": [None, 1]}, "properties": {"mmsi": 1}},
    )
    assert [s.id for s in found] == ["5", "2", "9", "1"]
    assert [s.under_way for s in found] == [False, True, False, True]
    with pytest.raises(ValueError):
        read_ships({"error": "busy"}, LAT, LON, 20, NOW)


def test_hearing():
    def said(*ages, **more):
        return hearing({"features": [ship(n, age=age, **more) for n, age in enumerate(ages)]}, NOW)

    assert said(60, 90, 1700) is None and said(*[60] * 10, *[50000] * 400) is None
    assert said() == "Nothing is being heard from this area, so ships may be passing unseen."
    assert "for 15 hours," in said(54000, 60000, 90000) and "for an hour," in said(3700) and "for 3 days," in said(260000)
    assert said(60, 54000).startswith("Only 1 ship heard") and said(60, 60, 9000).startswith("Only 2 ships heard")
    assert said(*[60] * 3, *[50000] * 400).startswith("Only 3 ships")  # Three of hundreds: strays.
    assert said(60, 60, 60, kind="aton").startswith("Nothing is being heard")
    assert hearing({"features": [None, {}, {"properties": {"seen": "?"}}]}, NOW).startswith("Nothing is being")


def test_impossible_facts_are_dropped():
    found = read(ship(1, 1, length=511, cog=360, heading=511, name="???"))[0]
    assert (found.length, found.course, found.heading, found.name) == (None, None, None, "MMSI 1")


@pytest.mark.parametrize(("code", "name", "length", "kind"), [
    (60, "A", 290, "cruise"), (60, "A", 30, "passenger"), (6, "A", 30, "passenger"), (79, "A", 9, "cargo"),
    (80, "A", 9, "tanker"), (90, "US WARSHIP 1", 9, "military"), (52, "A", 9, "tug"), (36, "A", 9, "sail"),
    (37, "A", 9, "pleasure"), (51, "A", 9, "service"), (None, "A", None, "other"), (0, "A", 9, "other"),
])
def test_kinds(code, name, length, kind):
    assert kind_of(code, name, length) == kind


def test_navy_call_signs():
    assert kind_of(80, "SOME NAME", 228, "NABC", "US") == "military"
    assert kind_of(80, "SOME NAME", 228, "NABC", "NL") == "tanker"
    assert kind_of(37, "SOME NAME", 12, "WDL1234", "US") == "pleasure"


def test_names_and_destinations():
    assert neat("EXAMPLE  STAR ?") == "Example Star"
    assert neat("USNS SAMPLE II") == "USNS Sample II"
    assert neat("JANE OF ANYWHERE") == "Jane of Anywhere"
    for said, meant in {
        "USSAN": "San Diego", "US NTD > US SAN": "San Diego", "US SFO 40": "San Francisco",
        "SAN DIEGO, CA": "San Diego, CA", "SAN DIEGO CA": "San Diego, CA", "SAN_DIEGO": "San Diego",
        "NOT DEFINED": "", "US^0UR0>0V92": "", " ????????0": "", "B 2 AANGEN": "", "XX XXX": "", "9": "", "": "",
    }.items():
        assert destination(said) == meant, said


def test_card_and_resting():
    found = read(ship(1, 1, sog=0), ship(2, 2, sog=0, length=12), ship(3, 5))
    assert [s["id"] for s in for_card(found, "large")] == ["3", "1"]
    assert [s["id"] for s in for_card(found, "none")] == ["3"]
    assert [s["id"] for s in for_card(found, "all")] == ["3", "1", "2"]


def test_summary():
    say = lambda *ships, metric=False: summarize_ships(read(*ships), 5, metric=metric)
    assert say().headline == "Quiet waters near home"
    assert say(ship(1, 1, sog=0)).focus is None
    assert say(ship(1, 18)).details == "No ships under way within 5 mi; 1 farther out."
    big = say(ship(1, -9, type=60, destination="USSAN"), ship(2, 1, length=10, type=37))
    assert big.headline == "Cruise ship passing"
    assert big.details == ("Ship 1, a cruise ship, 656 ft long, is 9.0 mi south, heading east at 10 knots, bound for San Diego.")
    assert big.near == 1
    one = say(ship(2, 0, 1, length=10, type=None, sog=1.2), metric=True)
    assert one.headline == "Vessel nearby"
    assert one.details == "Ship 2, a vessel, 10 m long, is 1.6 km east, heading east at 1 knot."
    small = [ship(n, n / 2, length=10, type=37) for n in range(1, 6)]
    assert say(*small[:2]).headline == "Two vessels nearby"
    assert say(*small).headline == "Busy waters nearby"
    assert say(*small).details.endswith("; 5 vessels under way within 5 mi.")


def test_credits():
    assert read_credits({"attribution": {
        "a": "Open Waters AIS (https://openwaters.io/ais/). Net (https://net.example)", "b": "Open Waters AIS (https://openwaters.io/ais/). other.example"}}) == [
        {"name": "Open Waters AIS", "url": "https://openwaters.io/ais/"},
        {"name": "Net", "url": "https://net.example"}, {"name": "other.example", "url": ""}]
    assert read_credits(None)[0]["name"] == "Open Waters AIS"
