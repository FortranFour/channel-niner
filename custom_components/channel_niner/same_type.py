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
# Light aircraft, private jets and helicopters, in the same way. A maker's name is not
# enough: Cirrus makes a propeller aircraft and a jet. A number alone is not either, so
# those are looked for after the maker.
_BEECH = r"(BEECH|RAYTHEON|HAWKER)(CRAFT)?\b.*?"
_OTHERS = tuple(
    (re.compile(code), re.compile(model, re.IGNORECASE))
    for code, model in (
        *((code, rf"(CESSNA|REIMS)\b.*?{number}(?!\d)") for code, number in (
            (r"C120", "120"), (r"C140", "140"), (r"C150", "150"), (r"C152", "152"),
            (r"C162", "162"), (r"C170", "170"), (r"C172|C72R", "172"), (r"C175", "175"),
            (r"C177|C77R", "177"), (r"C180", "180"), (r"C182|C82[RST]", "182"),
            (r"C185", "185"), (r"C188", "188"), (r"C195", "19[05]"), (r"C20[56]|T206", "20[56]"),
            (r"C207|T207", "207"), (r"C208", "208"), (r"[CPT]210", "210"), (r"T?303|C303", "303"),
            (r"C310", "310"), (r"C320", "320"), (r"C33[67]", "33[67]"), (r"C340", "340"),
            (r"C402", "402"), (r"C404", "404"), (r"C414", "414"), (r"C421", "421"),
            (r"C425", "425"), (r"C441", "441"), (r"C50[01]", "50[01]"), (r"C510", "510"),
            (r"C525|C25M", "525(?![ABC])"), (r"C25A", "(525A|CJ2)"), (r"C25B", "(525B|CJ3)"),
            (r"C25C", "(525C|CJ4)"), (r"C55[01]", "55[01]"), (r"C560", "560(?! ?XL)"),
            (r"C56X", "(560 ?XL|EXCEL|XLS)"), (r"C650", "650"), (r"C680", "680(?!A)"), (r"C68A", "(680A|LATITUDE)"),
            (r"C700", "(700|LONGITUDE)"), (r"C750", "(750|CITATION X(?!L))"),
        )),
        (r"SR20", r"SR-?20"),
        (r"SR22|S22T", r"SR-?22"),
        (r"SF50", r"SF-?50|VISION"),
        (r"P28[AB]", r"PA-?28(?!R)"),
        (r"P28[RST]|P28U", r"PA-?28R"),
        (r"PA32", r"PA-?32(?!R)"),
        (r"P32[RT]", r"PA-?32R"),
        (r"PA(1[1-8]|2[0-5]|30|34|38|44)", r"PA-?\d\d"),
        (r"PA27", r"PA-?2[37]"),
        (r"PA31|PAY[123]", r"PA-?31"),
        (r"PAY4", r"PA-?42"),
        (r"PA46|P46T|P46[CD]", r"PA-?46"),
        (r"J3", r"J-?3"),
        (r"BE33", _BEECH + r"33(?!\d)"),
        (r"BE35", _BEECH + r"(?<!\d)35(?!\d|-[A-Z]?33)"),
        (r"BE36|B36T", _BEECH + r"36(?!\d)"),
        (r"BE55", _BEECH + r"55(?!\d)"),
        (r"BE58", _BEECH + r"58(?!\d)"),
        (r"BE76", _BEECH + r"76(?!\d)|DUCHESS"),
        (r"BE9[LT]", _BEECH + r"(?<!\d)90(?!\d)"),
        (r"BE10", _BEECH + r"100(?!\d)"),
        (r"BE20", _BEECH + r"2[05]0(?!\d)"),
        (r"BE30|B350", _BEECH + r"3[05]0(?!\d)"),
        (r"BE40", _BEECH + r"400(?!\d)|MU-?300"),
        (r"M20[A-Z]?", r"M-?20"),
        (r"DA40", r"DA-? ?40"),
        (r"DA42", r"DA-? ?42"),
        (r"DA62", r"DA-? ?62"),
        (r"DV20|DA20", r"D[AV]-? ?20"),
        (r"AA1", r"AA-?1"),
        (r"AA5", r"AA-?5"),
        (r"RV\d\d?", r"RV-?\d"),
        (r"PC12", r"PC-?12"),
        (r"PC24", r"PC-?24"),
        (r"TBM[789]", r"TBM"),
        (r"P180", r"P-?\.?180"),
        (r"GLF4", r"G-?IV|G-?4[05]0|G-?300|GULFSTREAM IV"),
        (r"GLF5", r"G-?V(?!I)|G-?5[05]0|GULFSTREAM V(?!I)"),
        (r"GLF6", r"G-?VI(?!I)|G-?6[05]0"),
        (r"GA[4-8]C", r"GVI{2,}|G-?[4-8]00"),
        (r"G280", r"G-?280"),
        (r"GALX", r"G-?200|GALAXY"),
        (r"CL3[05]", r"BD-?100|CHALLENGER 3[05]0"),
        (r"CL60", r"CL-?600-?(1A11|2A12|2B16)|CHALLENGER 6[05]|CL-?6[05]\d(?!-)"),
        (r"GLEX|GL[5-8]T", r"BD-?700|GLOBAL"),
        (r"LJ3[156]", r"LEARJET\D*3[156]"),
        (r"LJ(40|45|70|75)", r"LEARJET\D*(4[05]|7[05])"),
        (r"LJ55", r"LEARJET\D*55"),
        (r"LJ60", r"LEARJET\D*60"),
        (r"E50P", r"(EMB|ERJ)[- ]?500|PHENOM 100"),
        (r"E55P", r"(EMB|ERJ)[- ]?505|PHENOM 300"),
        (r"E545|E550", r"(EMB|ERJ)[- ]?5(45|50)|LEGACY|PRAETOR"),
        (r"F2TH", r"(FALCON|MYSTERE)\D*2000"),
        (r"F900", r"(FALCON|MYSTERE)\D*900"),
        (r"FA50", r"(FALCON|MYSTERE)\D*50(?!\d)"),
        (r"FA[78]X", r"(FALCON|MYSTERE)\D*[78]X"),
        (r"HDJT", r"HA-?420|HONDA ?JET"),
        (r"EA50", r"EA-?500|ECLIPSE"),
        (r"R22", r"\bR-?22"),
        (r"R44", r"\bR-?44"),
        (r"R66", r"\bR-?66"),
        (r"B06", r"BELL\b.*?206"),
        (r"B407", r"BELL\b.*?407"),
        (r"B429", r"BELL\b.*?429"),
        (r"EC30", r"(EC|H)[- ]?130"),
        (r"EC35", r"(EC|H)[- ]?135"),
        (r"EC45", r"(EC|H)[- ]?145|BK[- ]?117"),
        (r"AS50", r"AS[- ]?350|H[- ]?125"),
    )
)
# Where the code and the model both carry the number, the two must be the same one.
_NUMBERED = re.compile(r"(PA|RV)-?(\d{1,2})", re.IGNORECASE)
_YEAR = re.compile(r"^\s*(19|20)\d\d\s+")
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
    `photographed` is the maker and model in the album's own record. For every type
    known here the record must name it. For others only another maker counts.
    """
    code, photographed = text(code).upper(), _YEAR.sub("", text(photographed))
    for kind, model in _AIRLINERS:
        if not kind.fullmatch(code):
            continue
        if not model.search(photographed):
            return False
        size = _SIZE_737.search(photographed)
        return not (size and code.startswith(("B73", "B3")) and size[1] != _size_737(code))
    for kind, model in _OTHERS:
        if not kind.fullmatch(code):
            continue
        if not model.search(photographed):
            return False
        numbers = _NUMBERED.fullmatch(code), _NUMBERED.search(photographed)
        return code == "PA27" or not all(numbers) or numbers[0][2] == numbers[1][2]
    flying, shown = _maker(text(described)), _maker(photographed)
    if flying is None or shown is None:
        return True
    return flying == shown


def _size_737(code: str) -> str:
    return {"B37M": "7", "B38M": "8", "B39M": "9", "B3XM": "1"}.get(code, code[3:])
