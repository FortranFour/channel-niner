"""Names and limits used throughout Channel Niner."""

from __future__ import annotations

DOMAIN = "channel_niner"
VERSION = "0.5.1"

CONF_ZONE = "zone"
CONF_RANGE = "range"
CONF_NEAR = "near"
CONF_BACKGROUND = "background_seconds"
CONF_WATCHED = "watched_seconds"
CONF_SHIPS = "ships"
CONF_SHIP_RANGE = "ship_range"
CONF_SHIP_NEAR = "ship_near"

DEFAULT_ZONE = "zone.home"
DEFAULT_RANGE_MILES = 10
DEFAULT_NEAR_MILES = 5
DEFAULT_BACKGROUND = 60
DEFAULT_WATCHED = 20
DEFAULT_SHIP_RANGE_MILES = 20
DEFAULT_SHIP_NEAR_MILES = 5
# Most positions reach Open Waters once a minute, so asking more often tells nothing.
SHIPS_WATCHED = 60
SHIPS_BACKGROUND = 300

# An aircraft is worth a mention of its own below this height, this close.
LOW_FEET = 3000
LOW_SHARE_OF_NEAR = 0.6

# Positions older than this are left out.
MAX_AGE_SECONDS = 30

POSITIONS_URL = "https://opendata.adsb.fi/api/v3/lat/{lat}/lon/{lon}/dist/{dist}"
ROUTE_URL = "https://vrs-standing-data.adsb.lol/routes/{start}/{callsign}.json"
SHIPS_URL = "https://ais.openwaters.io/v1/vessels?bbox={south},{west},{north},{east}"
PHOTO_URL = "https://airport-data.com/api/ac_thumb.json"
ALBUM_URL = "https://airport-data.com/api/ac_info.json"

USER_AGENT = (
    f"ChannelNiner/{VERSION} (Home Assistant; "
    "+https://github.com/FortranFour/channel-niner)"
)
