<p align="center"><img src="brand/logo.png" alt="Channel Niner" width="420"></p>

A live map of the aircraft flying near your home, for Home Assistant.

![The card, with invented flights near New York](docs/card.png)

Airlines used to let passengers listen in on the cockpit radio, on channel 9 of the armrest. Pilots
say "niner". This does not play the radio; it shows you who is up there.

- **Everything in the air around you** on one map, not only the nearest aircraft.
- **Smooth motion.** Aircraft glide along their expected path between updates, turns included.
- **Nine kinds of aircraft** with their own icons: propeller, twin propeller, private jet, airliner, heavy
  airliner, military jet, helicopter, tandem-rotor helicopter and Osprey. Color shows the altitude.
- **Where it is going.** Tap an aircraft for its route, estimated arrival, speed and a photograph. A route is
  shown only if it fits what the aircraft is doing.
- **A summary in plain words**, on the card and as a sensor you can use in automations.
- No account, no API key, no YAML.

## Install

You need Home Assistant 2025.3 or later.

1. Open **Settings > Marketplace**, choose **Add from link** and enter
   `https://github.com/FortranFour/channel-niner`, type **Integration**. On Home Assistant 2026.10 and
   earlier, do this in HACS under **Custom repositories**.
2. Install it. On Home Assistant 2026.10 and earlier, restart Home Assistant now.
3. Choose **Set up**, or go to **Settings > Devices & services > Add integration** and choose **Channel Niner**.
4. Edit a dashboard, add a card and choose **Channel Niner**. If it is not listed, reload the browser or
   restart the app.

By hand: copy `custom_components/channel_niner` into your `custom_components` folder, restart
Home Assistant and go on from step 3.

## The card

Everything can be set in the card's visual editor. In YAML, these are the defaults:

```yaml
type: custom:channel-niner-card
title: ""        # shown at the top of the card
rows: 5          # aircraft in the list; the others are faded on the map
height: 340      # of the map, in pixels
summary: true    # the summary above the map
labels: true     # names on the map
photos: true     # a photograph of the aircraft you tap
predict: true    # smooth motion between updates
legend: true     # the color key below the map
tile_url: ""     # another map source, such as https://tile.openstreetmap.org/{z}/{x}/{y}.png
title_size: 20   # in pixels
title_weight: 500
corner_radius:   # in pixels; empty follows your theme
```

To zoom, pinch, use the wheel or the + and − buttons.

## The integration

Under **Settings > Devices & services > Channel Niner > Configure** you can set the place to look around, how far
to look, what counts as nearby and how often to update. As supplied, positions are downloaded every 20 seconds
while a card is on someone's screen and every 60 seconds otherwise. One download serves all cards and sensors.

| Sensor | What it holds |
|---|---|
| Summary | A headline such as "Low-altitude flight nearby". Attributes: `details` (a full sentence), `low`, `callsign`, `registration`, `aircraft_type`, `altitude` and `route`. |
| Nearby aircraft | How many are within the nearby distance. |
| Closest aircraft | How far away the closest one is. |

For example, to be told when a helicopter comes close:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.channel_niner_summary
    to: "Helicopter nearby"
actions:
  - action: notify.notify
    data:
      message: "{{ state_attr('sensor.channel_niner_summary', 'details') }}"
```

"Low-altitude" means below 3,000 feet and within three fifths of the nearby distance. It takes precedence over
"Helicopter nearby".

## What to expect

- **Not everyone is shown.** Positions come from volunteers' receivers. Low aircraft may be missed where there are
  few of them, and military aircraft do not always say where they are.
- **Routes are looked up by flight number**, not taken from flight plans. A wrong one that happens to fit will
  slip through now and then, and an aborted landing can look like the start of the next leg.
- **Arrival times are estimates** from distance and speed.
- **Altitudes are not corrected for air pressure**, so an aircraft landing at sea level can read below zero. It is
  shown as "Near ground".
- **Airline names** are built in for about 45 airlines, mostly in North America. For others you see the
  registered owner or the type. Additions are welcome.

## Your privacy

| Who | What they receive | When |
|---|---|---|
| [adsb.fi](https://adsb.fi) | Your place, rounded to 0.01 degree (about a kilometer) | At every update |
| [adsb.lol](https://www.adsb.lol) | Flight numbers | For the flight in the summary and those you tap |
| [airport-data.com](https://airport-data.com) | An aircraft's address and registration | When you tap an aircraft |
| [OpenFreeMap](https://openfreemap.org) | Which part of the map you look at | When a map is shown |

Photographs and maps are loaded by your browser, the rest by Home Assistant. If OpenFreeMap cannot be reached the
card uses OpenStreetMap, which requires the address of your Home Assistant site with each request.

## Credits and terms

This card shows data that others give away. Please read their terms.

- Positions: [adsb.fi](https://github.com/adsbfi/opendata), for **personal, non-commercial use only**. Consider
  setting up a receiver for them.
- Routes: [adsb.lol](https://www.adsb.lol) and the Virtual Radar Server standing data, under the ODbL.
- Photographs: [airport-data.com](https://airport-data.com), © their photographers.
- Maps: [OpenFreeMap](https://openfreemap.org), © [OpenMapTiles](https://www.openmaptiles.org/), data from
  [OpenStreetMap](https://www.openstreetmap.org/copyright).
- Drawn with Leaflet, MapLibre GL and maplibre-gl-leaflet; their
  [licenses](custom_components/channel_niner/www/LICENSES.md) are included.

Channel Niner itself is under the [MIT license](LICENSE). It was written with Claude (Anthropic). It is not
connected with any airline, and must not be used for navigation or safety.
