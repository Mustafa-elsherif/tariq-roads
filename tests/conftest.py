from pathlib import Path

import pytest

HEADER = ",".join(
    [
        "holiday",
        "temp",
        "rain_1h",
        "snow_1h",
        "clouds_all",
        "weather_main",
        "weather_description",
        "date_time",
        "traffic_volume",
    ]
)


def sample(lines: list[str]) -> str:
    return "\n".join([HEADER, *lines]) + "\n"


@pytest.fixture
def source():
    path = Path(__file__).resolve().parent.parent / "data" / "Metro_Interstate_Traffic_Volume.csv"
    if not path.exists():
        pytest.skip("the source file has not been downloaded")
    return path
