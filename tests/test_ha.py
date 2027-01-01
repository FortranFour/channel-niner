"""Channel Niner running inside Home Assistant."""

from datetime import timedelta
import re
import time
from unittest.mock import patch

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)

from homeassistant.config_entries import ConfigEntryState
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from conftest import LAT, LON, plane

DOMAIN = "channel_niner"
FEED = f"https://opendata.adsb.fi/api/v3/lat/{LAT}/lon/{LON}/dist/10"
ROUTE = "https://vrs-standing-data.adsb.lol/routes/UA/UAL12.json"
PHOTO = "https://airport-data.com/api/ac_thumb.json"
ALBUM = "https://airport-data.com/api/ac_info.json"
OPTIONS = {"zone": "zone.home", "range": 10, "near": 5}


def body(*planes):
    return {"ac": list(planes), "now": time.time() * 1000}


def seaside(*ships):
    now = dt_util.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"type": "FeatureCollection", "attribution": {}, "features": [
        {"geometry": {"coordinates": [LON + 0.05, LAT]}, "properties": {
            "kind": "vessel", "mmsi": n, "name": f"SHIP {n}", "sog": sog, "cog": 90, "type": 70, "length": 200, "seen": now}}
        for n, sog in ships]}


async def start(hass, aioclient_mock, *planes, options=None):
    hass.config.units = US_CUSTOMARY_SYSTEM
    # Off the rounded position on purpose: only the rounded one may be sent.
    hass.config.latitude, hass.config.longitude = LAT + 0.0031, LON - 0.0042
    aioclient_mock.get(FEED, json=body(*planes))
    entry = MockConfigEntry(domain=DOMAIN, options={**OPTIONS, **(options or {})})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_setup_form(hass, aioclient_mock):
    hass.config.units = US_CUSTOMARY_SYSTEM
    aioclient_mock.get(FEED, json=body())
    hass.config.latitude, hass.config.longitude = LAT, LON
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert form["type"] == "form"
    wrong = await hass.config_entries.flow.async_configure(
        form["flow_id"], {"zone": "zone.home", "range": 5, "near": 9})
    assert wrong["errors"] == {"near": "near_beyond_range"}
    made = await hass.config_entries.flow.async_configure(form["flow_id"], OPTIONS)
    assert made["type"] == "create_entry"
    await hass.async_block_till_done()
    assert hass.states.get("sensor.channel_niner_summary").state == "Quiet skies near home"
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert again["reason"] == "single_instance_allowed"


async def test_sensors_and_privacy(hass, aioclient_mock):
    aioclient_mock.get(ROUTE, status=404)
    entry = await start(hass, aioclient_mock, plane("abc123", 2, flight="UAL12", t="B738"), plane("d", 8))
    assert entry.state is ConfigEntryState.LOADED
    summary = hass.states.get("sensor.channel_niner_summary")
    assert summary.state == "One flight nearby"
    assert summary.attributes["callsign"] == "UAL12"
    assert summary.attributes["route"] is None
    assert hass.states.get("sensor.channel_niner_nearby_aircraft").state == "1"
    assert float(hass.states.get("sensor.channel_niner_closest_aircraft").state) < 2.5
    sent = " ".join(str(call[1]) for call in aioclient_mock.mock_calls)
    assert "40.0031" not in sent and "100.0042" not in sent


async def test_card_hears_and_quickens(hass, aioclient_mock, hass_ws_client):
    entry = await start(hass, aioclient_mock, plane("abc123", 2, secret="x"))
    coordinator = entry.runtime_data.sky
    assert coordinator.update_interval == timedelta(seconds=60)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    first = await client.receive_json()
    assert first["success"]
    sky = (await client.receive_json())["event"]
    assert sky["ok"] and sky["aircraft"][0]["hex"] == "abc123" and "secret" not in sky["aircraft"][0]
    assert sky["range"] == 10 and sky["near"] == 5 and sky["metric"] is False
    assert coordinator.update_interval == timedelta(seconds=20)

    other = await hass_ws_client(hass)
    await other.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await other.receive_json()
    await other.receive_json()
    before = aioclient_mock.call_count
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=22))
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == before + 1  # One download for both.
    assert (await client.receive_json())["event"]["ok"]

    await client.send_json_auto_id({"type": "unsubscribe_events", "subscription": first["id"]})
    await client.receive_json()
    assert coordinator.update_interval == timedelta(seconds=20)
    await other.close()
    await hass.async_block_till_done()
    assert coordinator.update_interval == timedelta(seconds=60)


async def test_a_busy_service_is_asked_again(hass, aioclient_mock):
    entry = await start(hass, aioclient_mock, plane("abc123", 2))
    aioclient_mock.clear_requests()
    replies = [429, 200]

    async def answer(method, url, data):
        status = replies.pop(0)
        return AiohttpClientMockResponse(method, url, status=status, json=body(plane("new", 1)))

    aioclient_mock.get(FEED, side_effect=answer)
    with patch("custom_components.channel_niner.coordinator.asyncio.sleep") as wait:
        await entry.runtime_data.sky.async_refresh()
    assert wait.call_count == 1 and not replies
    assert entry.runtime_data.sky.data.planes[0].id == "new"


async def test_failure_is_told_once_it_lasts(hass, aioclient_mock, hass_ws_client):
    entry = await start(hass, aioclient_mock, plane("abc123", 2))
    coordinator = entry.runtime_data.sky
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    await client.receive_json()
    aioclient_mock.clear_requests()
    aioclient_mock.get(FEED, status=503)
    await coordinator.async_refresh()
    sky = (await client.receive_json())["event"]
    assert sky["ok"] and sky["aircraft"][0]["hex"] == "abc123"
    coordinator.data.stamp -= 100
    await coordinator.async_refresh()
    assert (await client.receive_json())["event"]["ok"] is False
    assert hass.states.get("sensor.channel_niner_summary").state == "unavailable"
    aioclient_mock.clear_requests()
    aioclient_mock.get(FEED, json=body())
    await coordinator.async_refresh()
    assert (await client.receive_json())["event"]["aircraft"] == []


async def test_routes_and_photos(hass, aioclient_mock, hass_ws_client):
    await start(hass, aioclient_mock)
    aioclient_mock.get(ROUTE, json={"_airports": [
        {"iata": "DEN", "location": "Denver", "lat": 39.86, "lon": -104.67},
        {"iata": "ORD", "location": "Chicago", "lat": 41.98, "lon": -87.9}]})
    client = await hass_ws_client(hass)

    async def ask(kind, **what):
        await client.send_json_auto_id({"type": f"{DOMAIN}/{kind}", **what})
        return (await client.receive_json())["result"]

    assert [s["code"] for s in (await ask("route", callsign="UAL12"))["stops"]] == ["DEN", "ORD"]
    before = aioclient_mock.call_count
    await ask("route", callsign="ual12 ")
    assert (await ask("route", callsign="../../x"))["stops"] == []
    assert (await ask("photo", hex="~12345"))["photo"] is None
    assert aioclient_mock.call_count == before

    good = {"image": "https://airport-data.com/a.jpg", "link": "https://airport-data.com/p/1", "photographer": "A"}
    aioclient_mock.get(PHOTO, json={"status": 200, "data": [good]})
    assert (await ask("photo", hex="abc123", registration="N1"))["photo"] == good
    aioclient_mock.clear_requests()
    aioclient_mock.get(PHOTO, json={"data": [{**good, "image": "https://evil.example/airport-data.com/a.jpg"}]})
    assert (await ask("photo", hex="abc124"))["photo"] is None

    # None of its own: one of the same model, and asked for only once.
    aioclient_mock.clear_requests()
    aioclient_mock.get(PHOTO, status=404)
    aioclient_mock.get(re.compile(r"https://commons\.wikimedia\.org/.*"), json={"query": {"pages": [{
        "title": "File:C.jpg", "imageinfo": [{"mime": "image/jpeg", "thumburl": "https://upload.wikimedia.org/c.jpg",
                                              "descriptionurl": "https://commons.wikimedia.org/wiki/File:C.jpg"}]}]}})
    other = (await ask("photo", hex="abc125", model="c172"))["photo"]
    assert other["image"].endswith("/c.jpg") and other["note"] == "Typical Cessna 172, not this aircraft"
    before = aioclient_mock.call_count
    assert (await ask("photo", hex="abc125", model="C172"))["photo"] == other
    assert (await ask("photo", hex="abc125", model="ZZZZ"))["photo"] is None
    assert aioclient_mock.call_count == before


async def test_a_number_used_before(hass, aioclient_mock, hass_ws_client):
    await start(hass, aioclient_mock, plane("ac2c10", 2, t="B38M", desc="BOEING 737 MAX 8", r="N8835Q"))
    client = await hass_ws_client(hass)

    async def ask(hex_, model):
        await client.send_json_auto_id({"type": f"{DOMAIN}/photo", "hex": hex_, "registration": "N1", "model": model})
        return await client.receive_json()

    good = {"image": "https://airport-data.com/a.jpg", "link": "https://airport-data.com/p/1", "photographer": "A"}
    aioclient_mock.get(PHOTO, json={"status": 200, "data": [good]})
    aioclient_mock.get(ALBUM, status=500)
    assert (await ask("ac2c10", "B38M"))["error"]["code"] == "unavailable"  # Cannot tell yet, so nothing is kept.
    aioclient_mock.clear_requests()
    aioclient_mock.get(PHOTO, json={"status": 200, "data": [good]})
    aioclient_mock.get(ALBUM, json={"reg": "N8835Q", "model": "1970 Aero Commander S2R", "status": 200})
    aioclient_mock.get(re.compile(r"https://commons\.wikimedia\.org/.*"), json={"query": {"pages": [{
        "title": "File:C.jpg", "imageinfo": [{"mime": "image/jpeg", "thumburl": "https://upload.wikimedia.org/c.jpg",
                                              "descriptionurl": "https://commons.wikimedia.org/wiki/File:C.jpg"}]}]}})
    shown = (await ask("ac2c10", "B38M"))["result"]["photo"]
    assert shown["note"] == "Typical Boeing 737 MAX 8, not this aircraft" and shown["image"].endswith("/c.jpg")
    before = aioclient_mock.call_count
    assert (await ask("ac2c10", "B38M"))["result"]["photo"] == shown
    assert aioclient_mock.call_count == before
    aioclient_mock.clear_requests()
    aioclient_mock.get(PHOTO, json={"status": 200, "data": [good]})
    aioclient_mock.get(ALBUM, json={"reg": "N1", "model": "2023 Boeing 737-8", "status": 200})
    assert (await ask("ac2c11", "B38M"))["result"]["photo"] == good


async def test_card_without_setup(hass, hass_ws_client):
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    assert (await client.receive_json())["error"]["code"] == "not_ready"


async def test_options_reload_metric_and_unload(hass, aioclient_mock, hass_client):
    entry = await start(hass, aioclient_mock)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    done = await hass.config_entries.options.async_configure(
        flow["flow_id"], {**OPTIONS, "watched_seconds": 30, "background_seconds": 120})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.runtime_data.sky.update_interval == timedelta(seconds=120)
    http = await hass_client()
    card = await http.get("/channel_niner_static/channel-niner-card.js")
    assert card.status == 200 and "channel-niner-card" in await card.text()
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_diagnostics_hide_the_place(hass, aioclient_mock):
    from custom_components.channel_niner.diagnostics import async_get_config_entry_diagnostics

    entry = await start(hass, aioclient_mock, plane("a", 1, t="C172"))
    told = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "C172" in told and "40.0" not in told and "zone" not in told


SHIPS = re.compile(r"https://ais\.openwaters\.io/v1/vessels\?bbox=.*")


async def test_ships_are_off_by_default(hass, aioclient_mock, hass_ws_client):
    await start(hass, aioclient_mock)
    assert hass.states.get("sensor.channel_niner_ship_summary") is None
    assert not [call for call in aioclient_mock.mock_calls if "openwaters" in str(call[1])]
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe_ships"})
    assert (await client.receive_json())["error"]["code"] == "ships_off"


async def test_ships(hass, aioclient_mock, hass_ws_client):
    aioclient_mock.get(SHIPS, json=seaside((1, 9), (2, 0)))
    entry = await start(hass, aioclient_mock, options={"ships": True})
    asked = [str(call[1]) for call in aioclient_mock.mock_calls if "openwaters" in str(call[1])]
    assert len(asked) == 1 and "0031" not in asked[0] and "0042" not in asked[0]
    summary = hass.states.get("sensor.channel_niner_ship_summary")
    assert summary.state == "Cargo ship passing"
    assert summary.attributes["ship"] == "Ship 1" and summary.attributes["ship_type"] == "Cargo ship"
    assert hass.states.get("sensor.channel_niner_ships_nearby").state == "1"
    sea = entry.runtime_data.sea
    assert sea.update_interval == timedelta(seconds=300)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe_ships", "resting": "none"})
    assert (await client.receive_json())["success"]
    told = (await client.receive_json())["event"]
    assert [ship["id"] for ship in told["ships"]] == ["1"] and told["at_rest"] == 1 and not told["calm"]
    assert sea.update_interval == timedelta(seconds=60)
    assert entry.runtime_data.sky.update_interval == timedelta(seconds=60)
    await client.close()
    await hass.async_block_till_done()
    assert sea.update_interval == timedelta(seconds=300)

    # Switched off again, the sensors go.
    hass.config_entries.async_update_entry(entry, options=OPTIONS)
    await hass.async_block_till_done()
    assert entry.runtime_data.sea is None
    assert hass.states.get("sensor.channel_niner_ship_summary") is None
    assert hass.states.get("sensor.channel_niner_summary").state == "Quiet skies near home"


async def test_nobody_listening(hass, aioclient_mock, hass_ws_client):
    water = seaside((1, 9), (2, 0), (3, 0), (4, 5))
    for one in water["features"]:
        one["properties"]["seen"] = (dt_util.utcnow() - timedelta(hours=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    aioclient_mock.get(SHIPS, json=water)
    await start(hass, aioclient_mock, options={"ships": True})
    summary = hass.states.get("sensor.channel_niner_ship_summary")
    assert summary.state == "No ship reports"
    assert summary.attributes["details"].startswith("Nothing has been heard from this area for 15 hours")
    assert hass.states.get("sensor.channel_niner_ships_nearby").state == "unknown"
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe_ships"})
    await client.receive_json()
    told = (await client.receive_json())["event"]
    assert told["ok"] and told["silent"] and told["calm"] and told["ships"] == []


async def test_aircraft_go_on_without_ships(hass, aioclient_mock):
    aioclient_mock.get(SHIPS, status=503)
    entry = await start(hass, aioclient_mock, plane("abc123", 2), options={"ships": True})
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.channel_niner_summary").state == "One flight nearby"
    assert hass.states.get("sensor.channel_niner_ship_summary").state == "unavailable"
    from custom_components.channel_niner.diagnostics import async_get_config_entry_diagnostics

    told = await async_get_config_entry_diagnostics(hass, entry)
    assert told["ships"] == {"last_update_success": False, "count": 0, "under_way": 0}


async def test_ship_photos(hass, aioclient_mock, hass_ws_client):
    water = seaside((1, 9), (2, 0))
    water["features"][0]["properties"]["imo"] = 9074729
    aioclient_mock.get(SHIPS, json=water)
    await start(hass, aioclient_mock, options={"ships": True})
    client = await hass_ws_client(hass)

    async def ask(ship):
        await client.send_json_auto_id({"type": f"{DOMAIN}/ship_photo", "ship": ship})
        return (await client.receive_json())["result"]["photo"]

    before = aioclient_mock.call_count
    assert await ask("2") is None and await ask("404") is None
    assert aioclient_mock.call_count == before  # No number, or not on the map.

    shown = {"mime": "image/jpeg", "width": 9, "height": 5, "thumburl": "https://upload.wikimedia.org/a.jpg",
             "descriptionurl": "https://commons.wikimedia.org/wiki/File:Ship_1.jpg", "extmetadata": {}}

    async def commons(method, url, data):
        asked = url.query
        if asked.get("gcmtype") == "subcat":
            assert asked["gcmtitle"] == "Category:IMO 9074729"
            pages = [{"title": "Category:Ship 1 (ship, 2000)", "pageprops": {"wikibase_item": "Q1"}}]
        else:
            assert asked["titles"] == "File:Ship 1.jpg"
            pages = [{"title": "File:Ship 1.jpg", "imageinfo": [shown]}]
        return AiohttpClientMockResponse(method, url, json={"query": {"pages": pages}})

    aioclient_mock.get(re.compile(r"https://commons\.wikimedia\.org/.*"), side_effect=commons)
    aioclient_mock.get(re.compile(r"https://www\.wikidata\.org/.*"), json={
        "claims": {"P18": [{"mainsnak": {"datavalue": {"value": "Ship 1.jpg"}}}]}})
    photo = await ask("1")
    assert photo["image"] == "https://upload.wikimedia.org/a.jpg" and photo["title"] == "Ship 1"
    before = aioclient_mock.call_count
    assert await ask("1") == photo
    assert aioclient_mock.call_count == before
