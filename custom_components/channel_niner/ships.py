"""Reading ship reports and describing the water.

Nothing here depends on Home Assistant, so it can be tested on its own.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import math
import re
from typing import Any

from .flights import COMPASS, KM_PER_MILE, miles_between, number, text
from .ship_photos import valid_imo

# Slower than this is at rest: ships at anchor swing, and receivers wander.
UNDER_WAY_KNOTS = 1.0
# A ship last heard longer ago may be somewhere else by now.
MOVING_KEPT = 15 * 60
RESTING_KEPT = 2 * 3600
# From this length a ship is worth showing at rest, and is seen from farther.
LARGE_METERS = 100
# Wherever there is a receiver, ships in harbor are heard every few minutes. Fewer than
# this many in so long, or a fiftieth of those known, and nobody is listening there.
HEARD_LATELY = 30 * 60
ENOUGH_HEARD = 3
LONGEST_METERS = 460  # The longest ship ever built was 458. Longer is a typing error.

RESTING_CHOICES = ("large", "all", "none")

NAMES = {
    "cruise": "Cruise ship",
    "passenger": "Passenger vessel",
    "cargo": "Cargo ship",
    "tanker": "Tanker",
    "military": "Military vessel",
    "fishing": "Fishing vessel",
    "tug": "Tug",
    "service": "Service vessel",
    "fast": "High-speed craft",
    "sail": "Sailing vessel",
    "pleasure": "Pleasure craft",
    "other": "Vessel",
}
MILITARY = re.compile(r"\bWARSHIP\b|\bGOV(ERNMEN)?T V(ESSE|S)L\b|^USNS\b|^USS\b|^COAST ?GUARD\b|^USCGC?\b")

# Call signs of US Navy, supply and Coast Guard ships, whatever type they claim.
US_MILITARY_CALL = re.compile(r"^N[A-Z]{3}$")

# Kept in capitals when names are written in upper and lower case.
CAPITALS = {
    "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "USS", "USNS", "USCG", "USCGC",
    "HMS", "HMCS", "MSC", "CMA", "CGM", "NYK", "APL", "OOCL", "MOL", "NOAA", "NOAAS", "US",
}
PORTS = {
    "USSAN": "San Diego", "USLAX": "Los Angeles", "USLGB": "Long Beach", "USNTD": "Port Hueneme",
    "USSFO": "San Francisco", "USOAK": "Oakland", "USSEA": "Seattle", "USTIW": "Tacoma",
    "USPDX": "Portland", "USHNL": "Honolulu", "USANC": "Anchorage", "USJNU": "Juneau", "USKTN": "Ketchikan",
    "USNYC": "New York", "USEWR": "Newark", "USBOS": "Boston", "USBAL": "Baltimore", "USPHL": "Philadelphia",
    "USORF": "Norfolk", "USCHS": "Charleston", "USSAV": "Savannah", "USJAX": "Jacksonville", "USMIA": "Miami",
    "USPEF": "Port Everglades", "USPCV": "Port Canaveral", "USTPA": "Tampa", "USMOB": "Mobile",
    "USMSY": "New Orleans", "USHOU": "Houston", "USGLS": "Galveston", "MXESE": "Ensenada", "MXENS": "Ensenada",
    "MXMZT": "Mazatlan", "MXZLO": "Manzanillo", "MXLZC": "Lazaro Cardenas", "MXCSL": "Cabo San Lucas",
    "MXPVR": "Puerto Vallarta", "MXVER": "Veracruz", "CAVAN": "Vancouver", "CAVIC": "Victoria",
    "CAPRR": "Prince Rupert", "CAMTR": "Montreal", "CAHAL": "Halifax", "PABLB": "Balboa", "PAONX": "Colon",
    "GBSOU": "Southampton", "GBFXT": "Felixstowe", "GBLON": "London", "NLRTM": "Rotterdam", "NLAMS": "Amsterdam",
    "BEANR": "Antwerp", "DEHAM": "Hamburg", "DEBRV": "Bremerhaven", "FRLEH": "Le Havre", "ESBCN": "Barcelona",
    "ESVLC": "Valencia", "ESALG": "Algeciras", "ITGOA": "Genoa", "GRPIR": "Piraeus", "SGSIN": "Singapore",
    "HKHKG": "Hong Kong", "CNSHA": "Shanghai", "CNNGB": "Ningbo", "CNYTN": "Yantian", "KRPUS": "Busan",
    "KRINC": "Incheon", "JPTYO": "Tokyo", "JPYOK": "Yokohama", "JPNGO": "Nagoya", "JPUKB": "Kobe",
    "TWKHH": "Kaohsiung", "AUSYD": "Sydney", "AUMEL": "Melbourne", "NZAKL": "Auckland", "AEDXB": "Dubai",
}  # fmt: skip
NOWHERE = re.compile(
    r"^(NOT DEFINED|UND(ETERMINED|EFINED)|UNKNOWN|NULL|NONE|PORT|HOME|N/?A|TBA|TBD|FOR ORDERS?"
    r"|PAX TRANSFER|CLASS ?B|B ?2 ?A.*)$"
)
CREDIT = re.compile(r"([^().][^()]*?)\s*\((https://[^)\s]+)\)")


@dataclass(frozen=True)
class Ship:
    """One ship, as last reported."""

    id: str
    name: str
    kind: str
    lat: float
    lon: float
    speed: float  # Knots, zero at rest.
    course: float | None
    heading: float | None
    length: float | None  # Meters.
    destination: str
    flag: str
    imo: int | None  # Larger ships only. Stays with a ship for life.
    heard: float  # Unix time.
    miles: float
    bearing: float

    @property
    def under_way(self) -> bool:
        """Whether it is going anywhere."""
        return self.speed > 0

    @property
    def large(self) -> bool:
        """Whether it can be seen from far off."""
        return self.length is not None and self.length >= LARGE_METERS


def neat(value: Any) -> str:
    """Names are sent in capitals: 'NORWEGIAN  STAR' becomes 'Norwegian Star'."""
    plain = re.sub(r"[_\s]+", " ", re.sub(r"[?\\\"@]", " ", text(value))).strip(" .,-")

    def word(match: re.Match[str]) -> str:
        found = match.group()
        if found in CAPITALS or not re.search(r"[AEIOUY]", found):
            return found
        return found[0] + found[1:].lower()

    return re.sub(
        r" (Of|And|The)(?= )",
        lambda match: match.group().lower(),
        re.sub(r"[A-Z]+(?:'[A-Z]+)?", word, plain),
    )


def destination(value: Any) -> str:
    """Where the crew says they are going, if that can be read at all."""
    plain = re.sub(r"[_\s]+", " ", text(value).upper()).strip(" .,-")
    plain = plain.rsplit(">", 1)[-1].strip()
    if re.search(r"[?^@<=]", plain) or NOWHERE.match(plain):
        return ""
    if port := PORTS.get(plain) or PORTS.get(plain[:6].replace(" ", "", 1)):
        return port
    if len(re.sub(r"[^A-Z]", "", plain)) < 4 or re.fullmatch(r"[A-Z]{2} [A-Z]{3}", plain):
        return ""
    if state := re.fullmatch(r"(.{4,}?)[ ,]+(CA|OR|WA|HI|AK|FL|TX|NY)", plain):
        return f"{neat(state[1])}, {state[2]}"
    return neat(plain)


def kind_of(
    code: float | None, name: str, length: float | None, call: str = "", flag: str = ""
) -> str:
    """The kind of ship, from its AIS type number."""
    if MILITARY.search(name.upper().replace("_", " ")) or (
        flag == "US" and US_MILITARY_CALL.match(call)
    ):
        return "military"
    number_ = int(code or 0)
    if number_ in (6, 7, 8):
        number_ *= 10  # Some crews enter only the first digit.
    if number_ == 35:
        return "military"
    if number_ == 30:
        return "fishing"
    if number_ in (31, 32, 52):
        return "tug"
    if number_ == 36:
        return "sail"
    if number_ == 37:
        return "pleasure"
    if 40 <= number_ < 50:
        return "fast"
    if number_ in (33, 34) or 50 <= number_ < 60:
        return "service"
    if 60 <= number_ < 70:
        return "cruise" if (length or 0) >= 150 else "passenger"
    if 70 <= number_ < 80:
        return "cargo"
    if 80 <= number_ < 90:
        return "tanker"
    return "other"


def _bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2, turn = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    y = math.sin(turn) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(turn)
    return math.degrees(math.atan2(y, x)) % 360


def _angle(value: Any) -> float | None:
    found = number(value)
    return found if found is not None and 0 <= found < 360 else None


def read_ship(
    raw: Any, lat: float, lon: float, reach: float, now: float
) -> Ship | None:
    """Return a usable report, or None."""
    if not isinstance(raw, dict):
        return None
    facts, spot = raw.get("properties"), raw.get("geometry")
    where = spot.get("coordinates") if isinstance(spot, dict) else None
    if not isinstance(facts, dict) or not isinstance(where, list) or len(where) < 2:
        return None
    if facts.get("kind", "vessel") != "vessel":
        return None  # Buoys and shore stations.
    at_lon, at_lat = number(where[0]), number(where[1])
    mmsi = facts.get("mmsi")
    if at_lat is None or at_lon is None or not mmsi:
        return None
    try:
        heard = datetime.fromisoformat(text(facts.get("seen")))
    except ValueError:
        return None
    heard_at = (heard if heard.tzinfo else heard.replace(tzinfo=UTC)).timestamp()
    speed = number(facts.get("sog")) or 0.0
    if speed < UNDER_WAY_KNOTS or speed > 100:  # 102.3 stands for "not known".
        speed = 0.0
    if now - heard_at > (MOVING_KEPT if speed else RESTING_KEPT):
        return None
    miles = miles_between(lat, lon, at_lat, at_lon)
    if miles > reach:
        return None
    length = number(facts.get("length"))
    if length is not None and not 0 < length <= LONGEST_METERS:
        length = None
    name, flag = text(facts.get("name")), text(facts.get("flag")).upper()[:2]
    call = text(facts.get("callsign")).upper()
    return Ship(
        id=str(mmsi),
        name=neat(name) or f"MMSI {mmsi}",
        kind=kind_of(number(facts.get("type")), name, length, call, flag),
        lat=at_lat,
        lon=at_lon,
        speed=speed,
        course=_angle(facts.get("cog")),
        heading=_angle(facts.get("heading")),
        length=length,
        destination=destination(facts.get("destination")),
        flag=flag,
        imo=valid_imo(facts.get("imo")),
        heard=min(heard_at, now),
        miles=miles,
        bearing=_bearing(lat, lon, at_lat, at_lon),
    )


def read_ships(
    body: Any, lat: float, lon: float, reach: float, now: float
) -> list[Ship]:
    """Read a whole download, nearest first."""
    listed = body.get("features") if isinstance(body, dict) else None
    if not isinstance(listed, list):
        raise ValueError("no ship list in the reply")
    found = [ship for raw in listed if (ship := read_ship(raw, lat, lon, reach, now))]
    found.sort(key=lambda ship: ship.miles)
    return found


def hearing(body: Any, now: float) -> str | None:
    """Say so if too little is heard to tell quiet water from a missing receiver."""
    listed = body.get("features") if isinstance(body, dict) else None
    ages = []
    for raw in listed if isinstance(listed, list) else []:
        facts = raw.get("properties") if isinstance(raw, dict) else None
        if not isinstance(facts, dict) or facts.get("kind", "vessel") != "vessel":
            continue
        try:
            seen = datetime.fromisoformat(text(facts.get("seen")))
        except ValueError:
            continue
        ages.append(max(0.0, now - (seen if seen.tzinfo else seen.replace(tzinfo=UTC)).timestamp()))
    fresh = sum(age <= HEARD_LATELY for age in ages)
    if fresh >= ENOUGH_HEARD and fresh * 50 >= len(ages):
        return None
    unseen = "so ships may be passing unseen."
    if fresh:
        return f"Only {fresh} ship{'s' if fresh > 1 else ''} heard in this area in the last half hour, {unseen}"
    if not ages:
        return f"Nothing is being heard from this area, {unseen}"
    hours = round(min(ages) / 3600)
    long = f"{hours // 24} days" if hours >= 48 else f"{hours} hours" if hours > 1 else "an hour"
    return f"Nothing has been heard from this area for {long}, {unseen}"


def read_credits(body: Any) -> list[dict[str, str]]:
    """Whom to thank, as the reply names them: a name and an address each."""
    named = body.get("attribution") if isinstance(body, dict) else None
    found: dict[str, str] = {"Open Waters AIS": "https://openwaters.io/ais/"}
    for line in named.values() if isinstance(named, dict) else []:
        rest = CREDIT.sub(lambda m: found.setdefault(m[1].strip(), m[2]) and "", text(line))
        if other := rest.strip(" .,;"):
            found.setdefault(other[:80], "")
    return [{"name": name, "url": url} for name, url in found.items()]


def for_card(ships: Iterable[Ship], resting: str) -> list[dict[str, Any]]:
    """What a card is sent. Ships under way come first."""
    shown = [
        ship
        for ship in ships
        if ship.under_way or resting == "all" or (resting == "large" and ship.large)
    ]
    shown.sort(key=lambda ship: not ship.under_way)
    return [asdict(ship) for ship in shown]


# ----------------------------------------------------------------- summary


@dataclass(frozen=True)
class SeaSummary:
    """The water in one headline and one sentence."""

    headline: str
    details: str
    near: int | None  # None if too little is heard to say.
    focus: Ship | None


def size(length: float, *, metric: bool) -> str:
    """A length in the home's own unit."""
    return f"{length:.0f} m" if metric else f"{length * 3.28084:,.0f} ft"


def summarize_ships(
    ships: list[Ship], near: float, *, metric: bool, place: str = "home",
    unheard: str | None = None,
) -> SeaSummary:
    """Describe the ships under way, which must be sorted nearest first.

    `unheard` is what to say instead of calling the water quiet.
    """
    unit = "km" if metric else "mi"
    scale = KM_PER_MILE if metric else 1.0
    span = f"{near * scale:.0f} {unit}"
    moving = [ship for ship in ships if ship.under_way]
    close = [ship for ship in moving if ship.miles <= near]
    # Large ships are seen from twice as far, and are what one looks up for.
    big = next((ship for ship in moving if ship.large and ship.miles <= near * 2), None)
    ship = big or (close[0] if close else None)
    if ship is None and unheard:
        return SeaSummary("No ship reports", unheard, None, None)
    if ship is None:
        beyond = f"; {len(moving)} farther out" if moving else ""
        return SeaSummary(
            f"Quiet waters near {place}", f"No ships under way within {span}{beyond}.", 0, None
        )
    count = len(close)
    if big:
        headline = f"{NAMES[ship.kind] if ship.kind != 'other' else 'Large ship'} passing"
    elif count >= 5:
        headline = "Busy waters nearby"
    elif count >= 3:
        headline = "Several vessels nearby"
    elif count == 2:
        headline = "Two vessels nearby"
    else:
        headline = f"{NAMES[ship.kind]} nearby"
    what = NAMES[ship.kind].lower()
    long = f", {size(ship.length, metric=metric)} long," if ship.length else ","
    details = (
        f"{ship.name}, {'an' if what[0] in 'aeiou' else 'a'} {what}{long} is "
        f"{ship.miles * scale:.1f} {unit} {COMPASS[round(ship.bearing / 45) % 8]}"
    )
    if ship.course is not None:
        details += f", heading {COMPASS[round(ship.course / 45) % 8]}"
    details += f" at {ship.speed:.0f} knot{'' if round(ship.speed) == 1 else 's'}"
    if ship.destination:
        details += f", bound for {ship.destination}"
    if count > 1:
        details += f"; {count} vessels under way within {span}"
    return SeaSummary(headline, details + ".", count, ship)
