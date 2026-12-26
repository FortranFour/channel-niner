"""Pictures of others like it."""

from custom_components.channel_niner.stand_ins import _CLASSES, _MODELS, sister_ship, typical_aircraft


def test_aircraft():
    assert typical_aircraft(" c172 ")[1] == "Typical Cessna 172, not this aircraft"
    assert typical_aircraft("S22T") == typical_aircraft("SR22")
    assert typical_aircraft("") is None and typical_aircraft("B738") is None
    codes = [code for codes, _, _ in _MODELS for code in codes.split()]
    assert len(codes) == len(set(codes)) and all(2 <= len(code) <= 4 for code in codes)


def test_ships():
    assert sister_ship("THURGOOD MARSHALL", "US", 228)[1] == "Sister ship USNS John Lewis, not this ship"
    assert sister_ship("USNS JOHN LEWIS", "US", 227)[1] == ""  # That is the one shown.
    assert sister_ship("COMFORT", "US", 272)[1].startswith("Sister ship USNS Mercy")
    for name, flag, meters in (("COMFORT", "US", 14), ("MERCY", "PH", 272), ("STONE", "US", None), ("", "US", 227),
                               ("LEWIS", "US", 227)):
        assert sister_ship(name, flag, meters) is None
    names = [name.strip() for group in _CLASSES for name in group.names.split(";")]
    assert len(names) == len(set(names)) and all(names)
    assert all(sister_ship(group.shown, "US", group.meters) == (group.file, "") for group in _CLASSES)
