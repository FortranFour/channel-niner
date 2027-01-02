"""Numbers that are used again."""

import pytest

from custom_components.channel_niner.same_type import is_airliner, same_type


@pytest.mark.parametrize(("code", "described", "photographed"), [
    ("B38M", "BOEING 737 MAX 8", "2022 Boeing 737-8"), ("B738", "BOEING 737-800", "2001 Boeing 737-8H4"),
    ("B737", "", "1998 Boeing 737-7H4"), ("B3XM", "", "Boeing 737-10"), ("A21N", "", "2020 Airbus A321-271NX"),
    ("E75L", "", "2015 Embraer ERJ 170-200 LR"), ("CRJ7", "", "Bombardier CL-600-2C10"), ("BCS1", "", "Airbus BD-500-1A10"),
    ("DH8D", "", "Bombardier DHC-8-402"), ("MD11", "", "McDonnell Douglas MD-11F"),
    ("C172", "CESSNA 172 Skyhawk", "1974 Cessna 172M"), ("C182", "CESSNA 182 Skylane", "Cessna T182T"),
    ("BE20", "BEECH 200 Super King Air", "1980 Raytheon B200"), ("ZZZZ", "", "1974 Piper PA-28"),
    ("GLF5", "GULFSTREAM AEROSPACE G-5", "Gulfstream G-V"),
    ("EC35", "AIRBUS HELICOPTERS H-135", "2009 Eurocopter EC 135 P2+"), ("B407", "BELL 407", "Bell 407"),
    ("SF50", "CIRRUS SF-50 Vision", "2019 Cirrus Design Corp SF50"), ("SR22", "", "2004 Cirrus Design Corp SR22"),
    ("S22T", "", "2015 Cirrus SR22T"), ("C172", "", "1976 Reims F172M"), ("C210", "", "1978 Cessna P210N"),
    ("C182", "", "1979 Cessna R182"), ("C206", "", "1981 Cessna TU206G"), ("C25B", "", "2012 Cessna 525B"),
    ("C56X", "", "2001 Cessna 560XL"), ("C560", "", "1993 Cessna 560"), ("C680", "", "2008 Cessna 680"),
    ("P28A", "", "1979 Piper PA-28-181"), ("P28R", "", "1977 Piper PA-28R-201"), ("PA32", "", "1974 Piper PA-32-300"),
    ("P32R", "", "1979 Piper PA-32RT-300"), ("PA34", "", "Piper PA-34-200T"), ("PA27", "", "1968 Piper PA-23-250"),
    ("BE35", "", "1964 Beech S35"), ("BE33", "", "1963 Beech 35-C33"), ("BE36", "", "2008 Hawker Beechcraft Corp G36"),
    ("BE9L", "", "1979 Beech C90"), ("B350", "", "2010 Hawker Beechcraft Corp B300"), ("M20P", "", "1978 Mooney M20J"),
    ("RV7", "", "2008 Smith John Vans RV-7A"), ("RV10", "", "Vans RV-10"), ("GLF5", "", "Gulfstream Aerospace GV-SP (G550)"),
    ("GLF4", "", "Gulfstream Aerospace G-IV"), ("GLF6", "", "Gulfstream Aerospace GVI"), ("GA5C", "", "Gulfstream GVII-G500"),
    ("CL30", "", "Bombardier BD-100-1A10"), ("CL60", "", "Bombardier Challenger 604"), ("CL60", "", "Bombardier CL-604"), ("C25B", "", "Cessna Citation CJ3"), ("GLF5", "", "Gulfstream V"), ("CL60", "", "Bombardier CL-600-2B16"), ("LJ75", "", "Learjet 45"),
    ("E55P", "", "Embraer EMB-505"), ("F2TH", "", "Dassault Falcon 2000EX"), ("FA8X", "", "Dassault Falcon 7X"),
    ("R44", "", "2006 Robinson R44 II"), ("B06", "", "1979 Bell 206B"), ("ZZZZ", "CIRRUS X", "2001 Cirrus SR22"),
])
def test_the_same(code, described, photographed):
    assert same_type(code, described, photographed)


@pytest.mark.parametrize(("code", "described", "photographed"), [
    ("B38M", "BOEING 737 MAX 8", "1970 Aero Commander S2R"), ("B38M", "BOEING 737 MAX 8", "Ayres S-2R"),
    ("B38M", "BOEING 737 MAX 8", "1985 Boeing 737-3H4"), ("B738", "BOEING 737-800", ""),
    ("B38M", "", "1968 Cessna 172K"), ("A20N", "AIRBUS A-320neo", "Airbus A330-243"), ("B789", "", "Boeing 777-224"),
    ("C172", "CESSNA 172 Skyhawk", "1964 Beech S35 Bonanza"), ("C172", "CESSNA 172 Skyhawk", "1966 Cessna 150F"),
    ("SR22", "CIRRUS SR-22", "1946 Piper J3C-65"),
    # One maker, and a propeller where there is a jet.
    ("SF50", "CIRRUS SF-50 Vision", "2004 Cirrus Design Corp SR22"), ("SR22", "", "2019 Cirrus Design Corp SF50"),
    ("SF50", "CIRRUS SF-50 Vision", ""), ("C172", "CESSNA 172 Skyhawk", ""), ("SR20", "", "Cirrus SR22"),
    ("C25B", "CESSNA 525B Citation CJ3", "1975 Cessna 172M"), ("C25B", "", "Cessna 525A"), ("C56X", "", "Cessna 560"),
    ("C68A", "", "Cessna 680"), ("C750", "", "1955 Cessna 170B"), ("C172", "", "1972 Piper PA-28-140"),
    ("P28A", "", "Piper PA-28R-200"), ("PA34", "", "Piper PA-44-180"), ("RV7", "", "Vans RV-10"), ("RV10", "", "Vans RV-12"),
    ("BE40", "", "Beech A36"), ("BE35", "", "Beech 35-C33"), ("BE58", "", "1958 Beech J35"), ("BE20", "", "Beech C90"),
    ("GLF4", "", "Gulfstream G-V"), ("GLF5", "", "Gulfstream GVI"), ("GLF5", "", "Grumman AA-5B"), ("E55P", "", "Embraer EMB-500"),
    ("PC24", "", "Pilatus PC-12/47E"), ("E50P", "", "Embraer EMB-110"), ("LJ45", "", "Learjet 35A"), ("R22", "", "Robinson R44"), ("R22", "", "Cirrus SR22"),
    ("GLEX", "", "Bombardier CL-600-2B19"), ("FA50", "", "Dassault Falcon 2000"), ("CL60", "", "Bombardier CL-600-2B19 CRJ"),
])
def test_another(code, described, photographed):
    assert not same_type(code, described, photographed)


def test_airliners():
    assert is_airliner("b38m") and is_airliner("E75L") and not is_airliner("C172") and not is_airliner("")
