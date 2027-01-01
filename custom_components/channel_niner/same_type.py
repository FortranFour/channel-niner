"""Whether a photograph is of the kind of aircraft that is flying.

Registrations are used again. The number on a new airliner may have been on a crop
duster before, and an album filed by number still shows the crop duster. Nothing here
depends on Home Assistant.
"""

from __future__ import annotations

import re

from .flights import text

# Makers as the registries write them. Names on one line are one maker, or merged.
_MAKERS = tuple(
    re.compile(rf"\b({names})\b", re.IGNORECASE)
    for names in (
        "BOEING|STEARMAN|MCDONNELL|DOUGLAS|MD HELICOPTERS|HUGHES",
        "AIRBUS|AEROSPATIALE|EUROCOPTER|MBB|MESSERSCHMITT|SUD AVIATION",
        "BOMBARDIER|CANADAIR|LEARJET|GATES LEARJET|DE HAVILLAND|DEHAVILLAND|DHC|CHALLENGER",
        "EMBRAER|EMPRESA BRASILEIRA|YABORA",
        "CESSNA|REIMS",
        "BEECH|BEECHCRAFT|RAYTHEON|HAWKER",
        "COLUMBIA|LANCAIR",
        "PIPER",
        "CIRRUS",
        "GULFSTREAM|ISRAEL AIRCRAFT|IAI|GRUMMAN|AMERICAN GENERAL|NORTHROP",
        "DASSAULT",
        "AERO COMMANDER|ROCKWELL|AYRES|THRUSH|NORTH AMERICAN|SABRELINER",
        "AIR TRACTOR",
        "LOCKHEED",
        "ROBINSON",
        "BELL|AGUSTA|AGUSTAWESTLAND|LEONARDO",
        "SIKORSKY|SCHWEIZER",
        "MOONEY",
        "DIAMOND",
        "PILATUS",
        "SOCATA|DAHER",
        "STINSON|TAYLORCRAFT|AERONCA|LUSCOMBE|ERCOUPE|BELLANCA|MAULE|AMERICAN CHAMPION",
    )
)

# Airliners by type code, and how a registry writes each. The groups are what must agree.
_AIRLINERS = tuple(
    (re.compile(code), re.compile(model, re.IGNORECASE))
    for code, model in (
        (r"B712", r"717"),
        (r"B73[2-9]|B3[789]M|B3XM", r"737"),
        (r"B74[0-9S]|B74R|BLCF", r"747"),
        (r"B75[23]", r"757"),
        (r"B76[234]", r"767"),
        (r"B77[23LW]", r"777"),
        (r"B78[89X]", r"787"),
        (r"A318|A319|A19N|A32[01]|A2[01]N", r"A-?(318|319|320|321)"),
        (r"A30[06B]|A3ST|A310", r"A-?(300|310)"),
        (r"A33[0-9]|A337", r"A-?330"),
        (r"A34[2-6]", r"A-?340"),
        (r"A35[9K]", r"A-?350"),
        (r"A388", r"A-?380"),
        (r"BCS[13]", r"A-?220|BD-?500|CS-?[13]00|C ?SERIES"),
        (r"CRJ[1279X]", r"CRJ|CL-?600-?2|REGIONAL JET"),
        (r"E13[5-9]|E14[05]|E45X", r"(EMB|ERJ)[- ]?1(3[5-9]|4[05])"),
        (r"E1[79]0|E75[LS]|E195|E29[05]", r"(EMB|ERJ|E)[- ]?(1(70|75|90|95))"),
        (r"DH8[A-D]", r"DHC-?8|DASH ?8|Q[- ]?[1-4]00"),
        (r"AT4[2-6]|AT7[2-6]", r"ATR"),
        (r"MD11", r"MD-?11"),
        (r"DC10", r"DC-?10|MD-?10"),
        (r"MD8[0-8]|MD90", r"MD-?[89]|DC-?9"),
    )
)
# Within the 737 family: 7 for a 737-700 or a MAX 7, and so on.
_SIZE_737 = re.compile(r"737-?(\d)")


def _maker(words: str) -> int | None:
    # The first one named counts: "HAWKER BEECHCRAFT", not what follows.
    found = [(hit.start(), n) for n, names in enumerate(_MAKERS) if (hit := names.search(words))]
    return min(found)[1] if found else None


def is_airliner(code: str) -> bool:
    """Whether a type code is that of a common airliner."""
    code = text(code).upper()
    return any(kind.fullmatch(code) for kind, _ in _AIRLINERS)


def same_type(code: str, described: str, photographed: str) -> bool:
    """Whether the aircraft now flying can be the one photographed.

    `code` is its type code and `described` its maker and model, both as just received;
    `photographed` is the maker and model in the album's own record. For airliners an
    unnamed model is not enough. For others only a clear contradiction counts.
    """
    code, photographed = text(code).upper(), text(photographed)
    for kind, model in _AIRLINERS:
        if not kind.fullmatch(code):
            continue
        if not model.search(photographed):
            return False
        size = _SIZE_737.search(photographed)
        return not (size and code.startswith(("B73", "B3")) and size[1] != _size_737(code))
    flying, shown = _maker(text(described)), _maker(photographed)
    if flying is None or shown is None:
        return True
    if flying != shown:
        return False
    # One maker's light aircraft: a 150 is not a 172.
    numbers = [re.search(r"CESSNA\D*(\d{3})", words, re.IGNORECASE) for words in (described, photographed)]
    return not all(numbers) or numbers[0][1] == numbers[1][1]


def _size_737(code: str) -> str:
    return {"B37M": "7", "B38M": "8", "B39M": "9", "B3XM": "1"}.get(code, code[3:])
