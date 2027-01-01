<p align="center"><img src="brand/logo.png" alt="Channel Niner" width="420"></p>

A live map of the aircraft flying near your home, for Home Assistant. Ships too, if you live by the water.

![The aircraft card, light and dark, with invented flights near New York](docs/card.png)

<sub>The flights are invented. The photograph is a public-domain stand-in by the US Air Force; yours come from airport-data.com.</sub>

Airlines used to let passengers listen in on the cockpit radio, on channel 9 of the armrest. Pilots
say "niner". This does not play the radio; it shows you who is up there.

- **Everything in the air around you** on one map, not only the nearest aircraft.
- **Smooth motion.** Aircraft glide along their expected path between updates, turns included.
- **Nine kinds of aircraft** with their own icons: propeller, twin propeller, private jet, airliner, heavy
  airliner, military jet, helicopter, tandem-rotor helicopter and Osprey. Color shows the altitude.
- **Where it is going.** Tap an aircraft for its route, estimated arrival, speed and a photograph. A route is
  shown only if it fits what the aircraft is doing.
- **A summary in plain words**, on the card and as a sensor you can use in automations.
- **Ships, if you like**, on a card of their own.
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

Everything can be set in the card's editor. In YAML, these are the defaults:

```yaml
type: custom:channel-niner-card
title: ""        # shown above the card
rows: 5          # aircraft in the list; the others are faded on the map
height: 340      # of the map, in pixels
summary: true    # the summary above the map
labels: true     # names on the map
photos: true     # a photograph of what you tap
predict: true    # smooth motion between updates
tile_url: ""     # another map source, such as https://tile.openstreetmap.org/{z}/{x}/{y}.png
center: [40.6892, -74.0445]        # another middle for the map than your home
center_name: Statue of Liberty     # and what to call it
```

`center` is for a dashboard you share: the map, the ring, distances and directions are then from there, and the summary,
which is worded from your home, is left out. Positions are still looked up around your home, and Home Assistant still
sends your home's position to the browser, so someone with a login can find it.

To zoom, pinch, use the wheel or the + and − buttons.

## The ship card

![The ship card, light and dark, with invented traffic near New York](docs/ships.png)

<sub>The traffic is invented. Torino is a real ship, photographed by
[W.carter](https://commons.wikimedia.org/wiki/File:Vehicles_Carrier_Torino_at_Skandiahamnen_2.jpg) (CC0).</sub>

Switch on **Also look for ships** under **Settings > Devices & services > Channel Niner > Configure**, then add the
**Channel Niner Ships** card. It shows ships and boats under way, and large ones at rest, with their type, size, speed
and where they say they are bound. Tap a ship for
details and, for many larger ships, a photograph. The settings are those of the other card and one more:

```yaml
type: custom:channel-niner-ships-card
resting: large   # ships docked or at anchor: large (100 meters or longer), all or none
```

Ship positions are downloaded once a minute while a ship card is on someone's screen and every 5 minutes otherwise.

## The integration

Under **Settings > Devices & services > Channel Niner > Configure** you can set the place to look around, how far
to look, what counts as nearby and how often to update. As supplied, positions are downloaded every 20 seconds
while a card is on someone's screen and every 60 seconds otherwise. One download serves all cards and sensors.

| Sensor | What it holds |
|---|---|
| Summary | A headline such as "Low-altitude flight nearby". Attributes: `details` (a full sentence), `low`, `callsign`, `registration`, `aircraft_type`, `altitude` and `route`. |
| Nearby aircraft | How many are within the nearby distance. |
| Closest aircraft | How far away the closest one is. |
| Ship summary | With ships on: a headline such as "Cruise ship passing". Attributes: `details`, `ship`, `ship_type`, `length` (meters), `speed` (knots) and `destination`. |
| Ships nearby | With ships on: how many are under way within the nearby distance. Unknown if too little is heard to say. |
| Closest ship | With ships on: how far away the closest one under way is. |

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
- **Ships are heard by shore receivers**, so some coasts have gaps, and small boats need not say where they are.
  On January 1, 2027, Open Waters [lost two large sources](https://openwaters.io/updates/ais-coverage-is-changing/), and
  with them much of some coasts. Where next to nothing is heard, the card says "No ship reports" rather than that the
  water is quiet. A receiver of your own, shared with Open Waters, fills the gap for you and your neighbors.
  Positions can be several minutes old; the map shows where each ship should be by now, and stops it at the shore.
- **What a ship says about itself is typed in by its crew.** Types, sizes and destinations can be wrong or out of date.
- **Ship photographs** are looked up by IMO number, which small boats do not have, and shown only if the name agrees too.
  They can be old; the year is given.
- **Some photographs are stand-ins.** Many small aircraft have never been photographed. For about 150 common types you
  see another of the same model. So you do when the photograph on file is of another kind of aircraft, as registrations
  are used again: a new airliner can have the number of an old crop duster. For some US Navy and Coast Guard ships you
  see a sister ship. The card says so below it.

## Your privacy

| Who | What they receive | When |
|---|---|---|
| [adsb.fi](https://adsb.fi) | Your place, rounded to 0.01 degree (about a kilometer) | At every update |
| [Open Waters](https://openwaters.io/ais/) | The area around your place, from the same rounded middle | At every ship update, if ships are on |
| [adsb.lol](https://www.adsb.lol) | Flight numbers | For the flight in the summary and those you tap |
| [airport-data.com](https://airport-data.com) | An aircraft's address and registration | When you tap an aircraft, for its photograph and to check what it shows |
| [Wikimedia](https://commons.wikimedia.org) | A ship's IMO number or the name of a stand-in's file, then the picture itself | When you tap a ship, or an aircraft without a photograph of its own |
| [OpenFreeMap](https://openfreemap.org) | Which part of the map you look at | When a map is shown |

Photographs and maps are loaded by your browser, the rest by Home Assistant. If OpenFreeMap cannot be reached the
card uses OpenStreetMap, which requires the address of your Home Assistant site with each request.

## Credits and terms

This card shows data that others give away. Please read their terms.

- Positions: [adsb.fi](https://github.com/adsbfi/opendata), for **personal, non-commercial use only**. Consider
  setting up a receiver for them.
- Routes: [adsb.lol](https://www.adsb.lol) and the Virtual Radar Server standing data, under the ODbL.
- Ships: [Open Waters AIS](https://openwaters.io/ais/), free for **non-commercial use**, and the networks it names,
  such as [AISHub](https://www.aishub.net). They are credited on the card.
- Photographs of aircraft: [airport-data.com](https://airport-data.com), © their photographers.
- Photographs of ships, and stand-ins: [Wikimedia Commons](https://commons.wikimedia.org), each under the license named below it.
- Maps: [OpenFreeMap](https://openfreemap.org), © [OpenMapTiles](https://www.openmaptiles.org/), data from
  [OpenStreetMap](https://www.openstreetmap.org/copyright).
- Drawn with Leaflet, MapLibre GL and maplibre-gl-leaflet; their
  [licenses](custom_components/channel_niner/www/LICENSES.md) are included.

Channel Niner itself is under the [MIT license](LICENSE). It was written with Claude (Anthropic). It is not
connected with any airline, and must not be used for navigation or safety.
