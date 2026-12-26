# Changelog

## 0.2.0

- A fuller visual editor, in sections: map, aircraft details and appearance.
- New settings: `title_size`, `title_weight`, `corner_radius` and `legend`.
- A lighter title and a more compact summary.
- Changing the title or appearance in the editor no longer redraws the map.

## 0.1.1

- When adsb.fi is busy, for example because another program at home asked it in the same second, wait and try
  again, and keep showing the last positions for up to 90 seconds before saying that they are unavailable.

## 0.1.0

First release.

- A live map and list of the aircraft flying nearby, with smooth motion between updates.
- Nine kinds of aircraft, each with its own icon.
- Routes, checked against what the aircraft is doing, and estimated arrival times.
- Photographs of the aircraft you tap.
- Sensors for a summary of the sky, the number of aircraft nearby and the closest one.
- Setup and options in the user interface. Miles or kilometers, following Home Assistant.
