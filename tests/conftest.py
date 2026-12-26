import pytest

LAT, LON = 40.0, -100.0


def plane(hex_, north=0.0, east=0.0, **extra):
    """An aircraft some miles from the middle."""
    return {
        "hex": hex_,
        "lat": LAT + north / 69.0,
        "lon": LON + east / 52.9,
        "seen_pos": 1,
        "alt_baro": 8000,
        "gs": 120,
        "track": 90,
        "baro_rate": 0,
        **extra,
    }


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    yield
