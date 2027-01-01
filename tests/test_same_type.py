"""Numbers that are used again."""

import pytest

from custom_components.channel_niner.same_type import is_airliner, same_type


@pytest.mark.parametrize(("code", "described", "photographed"), [
    ("B38M", "BOEING 737 MAX 8", "2022 Boeing 737-8"), ("B738", "BOEING 737-800", "2001 Boeing 737-8H4"),
    ("B737", "", "1998 Boeing 737-7H4"), ("B3XM", "", "Boeing 737-10"), ("A21N", "", "2020 Airbus A321-271NX"),
    ("E75L", "", "2015 Embraer ERJ 170-200 LR"), ("CRJ7", "", "Bombardier CL-600-2C10"), ("BCS1", "", "Airbus BD-500-1A10"),
    ("DH8D", "", "Bombardier DHC-8-402"), ("MD11", "", "McDonnell Douglas MD-11F"),
    ("C172", "CESSNA 172 Skyhawk", "1974 Cessna 172M"), ("C182", "CESSNA 182 Skylane", "Cessna T182T"),
    ("BE20", "BEECH 200 Super King Air", "1980 Raytheon B200"), ("C172", "", "1974 Piper PA-28"),
    ("C172", "CESSNA 172 Skyhawk", ""), ("GLF5", "GULFSTREAM AEROSPACE G-5", "Gulfstream G-V"),
    ("EC35", "AIRBUS HELICOPTERS H-135", "2009 Eurocopter EC 135 P2+"), ("B407", "BELL 407", "Bell 407"),
])
def test_the_same(code, described, photographed):
    assert same_type(code, described, photographed)


@pytest.mark.parametrize(("code", "described", "photographed"), [
    ("B38M", "BOEING 737 MAX 8", "1970 Aero Commander S2R"), ("B38M", "BOEING 737 MAX 8", "Ayres S-2R"),
    ("B38M", "BOEING 737 MAX 8", "1985 Boeing 737-3H4"), ("B738", "BOEING 737-800", ""),
    ("B38M", "", "1968 Cessna 172K"), ("A20N", "AIRBUS A-320neo", "Airbus A330-243"), ("B789", "", "Boeing 777-224"),
    ("C172", "CESSNA 172 Skyhawk", "1964 Beech S35 Bonanza"), ("C172", "CESSNA 172 Skyhawk", "1966 Cessna 150F"),
    ("SR22", "CIRRUS SR-22", "1946 Piper J3C-65"),
])
def test_another(code, described, photographed):
    assert not same_type(code, described, photographed)


def test_airliners():
    assert is_airliner("b38m") and is_airliner("E75L") and not is_airliner("C172") and not is_airliner("")
