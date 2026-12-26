"""Reading reports, checking routes and describing the sky."""

import pytest

from custom_components.channel_niner.flights import (
    current_leg,
    read_all,
    read_stops,
    summarize,
)

from conftest import LAT, LON, plane

PLACES = {
    "SAN": (32.7336, -117.19),
    "SEA": (47.449, -122.309),
    "MIA": (25.79, -80.29),
    "ORD": (41.98, -87.9),
    "AUS": (30.19, -97.67),
    "DEN": (39.86, -104.67),
    "SJC": (37.3626, -121.929),
    "PHX": (33.4343, -112.012),
    "LAX": (33.94, -118.4),
}


def read(*planes, reach=10):
    return read_all({"ac": list(planes)}, LAT, LON, reach)[0]


def test_leaves_out_what_cannot_be_shown():
    planes = read(
        plane("a", 1),
        plane("ground", 1, alt_baro="ground"),
        plane("old", 1, seen_pos=31),
        plane("undated", 1, seen_pos=None),
        plane("far", 12),
        {"hex": "nowhere"},
        "nonsense",
        plane("b", 0.5),
    )
    assert [p.id for p in planes] == ["b", "a"]


@pytest.mark.parametrize("body", [None, [], {}, {"ac": None}])
def test_a_reply_without_a_list_is_an_error(body):
    with pytest.raises(ValueError):
        read_all(body, LAT, LON, 10)


def fly(route, lat, lon, climb, track, altitude):
    stops = [{"code": c, "city": c, "lat": PLACES[c][0], "lon": PLACES[c][1]} for c in route.split("-")]
    raw = {"hex": "a", "lat": lat, "lon": lon, "seen_pos": 0, "alt_baro": altitude,
           "gs": 250, "track": track, "baro_rate": climb}
    leg = current_leg(read_all({"ac": [raw]}, lat, lon, 5)[0][0], stops)
    return f"{leg[0]['code']}-{leg[1]['code']}" if leg else None


@pytest.mark.parametrize(
    ("route", "where", "expected"),
    [
        ("SEA-SAN-SEA", (32.8, -117.35, 2000, 300, 6000), "SAN-SEA"),
        ("SEA-SAN-SEA", (32.95, -117.0, -900, 200, 6000), "SEA-SAN"),
        ("MIA-ORD-SAN", (32.75, -116.9, -900, 275, 5000), "ORD-SAN"),
        ("LAX-PHX", (33.5, -115.5, 0, 95, 33000), "LAX-PHX"),
        # Flight numbers listed for some other day's flight.
        ("AUS-DEN", (32.75, -116.9, -900, 275, 5000), None),
        ("SJC-PHX", (32.8, -117.2, -768, 120, 7825), None),
        ("SJC-SAN", (32.8, -117.35, 2000, 300, 6000), None),
    ],
)
def test_only_the_leg_being_flown(route, where, expected):
    assert fly(route, *where) == expected


def test_stops_need_a_place_and_a_code():
    body = {"_airports": [{"iata": "SAN", "location": "San Diego", "lat": 32.7, "lon": -117.2},
                          {"iata": "XXX", "lat": None, "lon": 1}, {"lat": 1, "lon": 1}, None]}
    assert [s["code"] for s in read_stops(body)] == ["SAN"]
    assert read_stops(None) == read_stops({"_airports": "x"}) == []


def test_summary_prefers_low_then_helicopter_then_closest():
    high = plane("h", 1, flight="UAL1 ", t="B738")
    rotor = plane("r", 2, category="A7", r="N1")
    low = plane("l", 2.5, alt_baro=1100, r="N2", t="C172", baro_rate=-500)
    assert summarize(read(high, rotor, low), 5, metric=False).headline == "Low-altitude flight nearby"
    assert summarize(read(high, rotor), 5, metric=False).headline == "Helicopter nearby"
    said = summarize(read(high, low), 5, metric=False)
    assert said.details == ("Aircraft N2 (C172) is 2.5 mi away at 1,100 ft, heading east at 138 mph"
                            " and descending; 2 aircraft within 5 mi.")
    assert summarize(read(high, low), 5, metric=True).details == (
        "Aircraft N2 (C172) is 4.0 km away at 1,100 ft, heading east at 222 km/h"
        " and descending; 2 aircraft within 8 km.")


def test_summary_of_quiet_and_odd_skies():
    assert summarize([], 5, metric=False).details == "No aircraft within 5 mi."
    assert summarize(read(plane("a", 8)), 5, metric=False).details == "No aircraft within 5 mi; 1 farther out."
    below_zero = summarize(read(plane("a", 1, alt_baro=-175)), 5, metric=False)
    assert "near the ground" in below_zero.details
    bare = plane("a", 1)
    for key in ("alt_baro", "gs", "track"):
        del bare[key]
    assert summarize(read(bare), 5, metric=False).details == "Aircraft is 1.0 mi away with altitude unreported."
