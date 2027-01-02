# Changelog

## 0.5.1

- The photograph of an aircraft is shown only when the album's own record names the same model, for
  light aircraft, private jets and helicopters too. Until now the same maker was enough for most of
  them, so a Cirrus jet could be shown with a picture of a Cirrus propeller aircraft. When the record
  does not say, a typical photograph of the type is shown instead, and the card says so.

## 0.5.0

- The right aircraft in the photograph. Registrations are used again, so a new Southwest 737 could be shown as the crop
  duster that had its number before. The card now asks airport-data.com what is in the picture, and if that is another
  kind of aircraft, it shows a typical one of the right model and says so.
- Typical photographs for 43 more types: the common airliners.
- "No ship reports" instead of "Quiet waters" where next to nothing is being heard, with how long it has been. Open
  Waters, the source of ship positions, lost two large sources on January 1, 2027, and some coasts are no longer
  covered. The sensor for ships nearby is then unknown rather than 0.

## 0.4.1

- Ships stop at the shore. Between reports a ship is carried forward along its course, and one coming in to dock could
  go on for blocks into town. The card now looks at the water on the map and holds the ship at the last of it until it is
  heard from again. Where the map cannot tell, it goes on for 3 minutes instead of 8.

## 0.4.0

- `center`: another middle for a card's map than your home, such as a landmark, for a dashboard you share. Distances
  and directions in that card are then from there, and the summary, which is worded from your home, is left out.

## 0.3.1

- Many small aircraft have never been photographed for airport-data.com. For about 110 common types, the card now shows
  one of the same model instead, from Wikimedia Commons, and says so: "Typical Cessna 172, not this aircraft".
- The same for US Navy support ships, national security cutters and some others: a sister ship, named as such.

## 0.3.0

- Photographs of ships you tap, from Wikimedia Commons, with the photographer, year and license. One is shown only if
  both the ship's number and its name agree, so renamed ships and small boats go without.

## 0.2.1

- Ships keep moving for up to 8 minutes after they were last heard, instead of 4. Some places are reported only every
  5 minutes, and ships there stopped and started.
- A new icon, with a ship.

## 0.2.0

- Ships. A second card, **Channel Niner Ships**, shows the ships and boats near home on the same kind of map, with
  twelve kinds of vessel, smooth motion, a list and a summary. It is optional: switch on "Also look for ships" in
  the settings. Positions come from Open Waters AIS, without an account or API key.
- Sensors for ships: a summary, the number nearby and the closest one under way.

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
