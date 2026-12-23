"""One row per hour on a full hourly grid, with the source file's faults fixed or marked.

The file has 48,204 lines for 40,575 distinct hours: an hour with several weather reports
repeats its count once per report. Some hours are missing, including a gap of ten months
in 2014-15. Ten temperatures read 0 kelvin and one hour claims 9,831 mm of rain. Holidays
are marked only on the midnight hour.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

import numpy as np

from .data import Row

# The worst weather reported in an hour decides its label.
SEVERITY = [
    "Clear",
    "Clouds",
    "Smoke",
    "Haze",
    "Mist",
    "Fog",
    "Drizzle",
    "Rain",
    "Squall",
    "Snow",
    "Thunderstorm",
]
MAX_RAIN_MM = 100.0  # an hour above this is a sensor or entry fault, not weather
MIN_TEMP_K = 200.0  # Minneapolis has never been near -73 C


@dataclass
class Series:
    """Hourly arrays on one grid; NaN where nothing was recorded or a value was refused."""

    start: np.datetime64
    volume: np.ndarray
    temp_c: np.ndarray
    rain_mm: np.ndarray
    snow_mm: np.ndarray
    clouds: np.ndarray
    weather: np.ndarray  # index into SEVERITY, -1 when missing
    holiday: np.ndarray  # name of the day's holiday, "" when none
    report: dict = field(default_factory=dict)

    @property
    def times(self) -> np.ndarray:
        return self.start + np.arange(len(self.volume)).astype("timedelta64[h]")

    def __len__(self) -> int:
        return len(self.volume)


def gaps(observed: np.ndarray) -> list[tuple[int, int]]:
    """Runs of missing hours as (first index, length)."""
    runs, start = [], None
    for i, ok in enumerate(observed):
        if not ok and start is None:
            start = i
        elif ok and start is not None:
            runs.append((start, i - start))
            start = None
    if start is not None:
        runs.append((start, len(observed) - start))
    return runs


def build(rows: list[Row]) -> Series:
    by_hour: dict = defaultdict(list)
    for row in rows:
        by_hour[row.time].append(row)
    first, last = min(by_hour), max(by_hour)
    size = int((last - first) / timedelta(hours=1)) + 1
    nan = np.full(size, np.nan)
    s = Series(
        start=np.datetime64(first, "h"),
        volume=nan.copy(),
        temp_c=nan.copy(),
        rain_mm=nan.copy(),
        snow_mm=nan.copy(),
        clouds=nan.copy(),
        weather=np.full(size, -1),
        holiday=np.full(size, "", dtype=object),
    )
    conflicts = refused_temp = refused_rain = 0
    holidays = {}
    for when, group in by_hour.items():
        i = int((when - first) / timedelta(hours=1))
        volumes = {r.volume for r in group}
        conflicts += len(volumes) > 1
        s.volume[i] = float(np.median(sorted(volumes)))
        head = group[0]
        if head.temp_k >= MIN_TEMP_K:
            s.temp_c[i] = round(head.temp_k - 273.15, 2)
        else:
            refused_temp += 1
        rain = max(r.rain_mm for r in group)
        if rain <= MAX_RAIN_MM:
            s.rain_mm[i] = rain
        else:
            refused_rain += 1
        s.snow_mm[i] = max(r.snow_mm for r in group)
        s.clouds[i] = head.clouds
        s.weather[i] = max(SEVERITY.index(r.weather) for r in group)
        for r in group:
            if r.holiday:
                holidays[when.date()] = r.holiday
    days = s.times.astype("datetime64[D]").astype(object)
    for i, day in enumerate(days):
        s.holiday[i] = holidays.get(day, "")
    runs = gaps(~np.isnan(s.volume))
    longest = max(runs, key=lambda r: r[1], default=(0, 0))
    s.report = {
        "lines": len(rows),
        "hours_recorded": len(by_hour),
        "repeated_lines": len(rows) - len(by_hour),
        "hours_with_conflicting_counts": conflicts,
        "hours_on_grid": size,
        "hours_missing": int(np.isnan(s.volume).sum()),
        "gaps": len(runs),
        "longest_gap_hours": longest[1],
        "longest_gap_starts": str(s.start + np.timedelta64(longest[0], "h")),
        "temperatures_refused": refused_temp,
        "rain_refused": refused_rain,
        "holidays": len(holidays),
    }
    return s
