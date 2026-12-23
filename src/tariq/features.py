"""What a forecaster knows at an origin hour about each of the next 24 hours.

Everything comes from hours up to the origin, except the calendar of the target hour and,
in the weather version, the weather that hour turned out to have. Real weather forecasts
are not perfect, so the weather version shows the most weather can add, not what a
deployed system would get.
"""

from __future__ import annotations

import numpy as np

from .clean import Series

HORIZON = 24
WEEK = 168
BASE = (
    "horizon",
    "hour",
    "weekday",
    "holiday",
    "day_of_year",
    "now",
    "hour_before",
    "day_before",
    "week_before",
    "usual",
    "level",
)
WEATHER = ("temp_c", "rain_mm", "snow_mm", "clouds", "weather")


def names(weather: bool) -> tuple[str, ...]:
    return BASE + WEATHER if weather else BASE


def calendar(series: Series) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hour of day, weekday (Monday 0) and day of year for every hour of the grid."""
    times = series.times
    hours = (times - times.astype("datetime64[D]")).astype(int)
    days = times.astype("datetime64[D]")
    weekday = (days.astype(int) + 3) % 7  # 1970-01-01 was a Thursday
    year_start = days.astype("datetime64[Y]").astype("datetime64[D]")
    return hours, weekday, (days - year_start).astype(int) + 1


def hour_of_week(series: Series) -> np.ndarray:
    hours, weekday, _ = calendar(series)
    return weekday * 24 + hours


def profile(series: Series, upto: int) -> np.ndarray:
    """Median count for each of the 168 hours of the week, from ordinary days before `upto`."""
    week = hour_of_week(series)[:upto]
    volume = series.volume[:upto]
    ordinary = (series.holiday[:upto] == "") & ~np.isnan(volume)
    return np.array([np.median(volume[ordinary & (week == k)]) for k in range(WEEK)])


def level(series: Series, usual: np.ndarray, week: np.ndarray, origin: int) -> float:
    """How busy the last 24 hours were against their usual counts; NaN with under 12 hours."""
    span = slice(max(origin - 23, 0), origin + 1)
    seen = series.volume[span]
    ok = ~np.isnan(seen)
    if ok.sum() < 12:
        return np.nan
    return float(seen[ok].sum() / usual[week[span]][ok].sum())


def at(values: np.ndarray, index: int) -> float:
    return float(values[index]) if 0 <= index < len(values) else np.nan


class Grid:
    """The calendar of a series, computed once and shared by every origin."""

    def __init__(self, series: Series, usual: np.ndarray):
        self.series, self.usual = series, usual
        self.hours, self.weekday, self.yday = calendar(series)
        self.week = self.weekday * 24 + self.hours
        self.holiday = (series.holiday != "").astype(float)

    def rows(self, origin: int, weather: bool) -> np.ndarray:
        """Features for the 24 hours after `origin`, whether or not they were counted.

        Hours past the end of the series get the calendar they would have had.
        """
        s, v = self.series, self.series.volume
        busy = level(s, self.usual, self.week, origin)
        out = []
        for h in range(1, HORIZON + 1):
            j = origin + h
            if j < len(v):
                hour, day, holiday, yday, week = (
                    self.hours[j],
                    self.weekday[j],
                    self.holiday[j],
                    self.yday[j],
                    self.week[j],
                )
            else:  # past the last hour: step the calendar on from the last one
                k = len(v) - 1
                ahead = j - k
                hour = (self.hours[k] + ahead) % 24
                day = (self.weekday[k] + (self.hours[k] + ahead) // 24) % 7
                holiday, yday, week = (
                    0.0,
                    self.yday[k] + (self.hours[k] + ahead) // 24,
                    day * 24 + hour,
                )
            row = [
                h,
                hour,
                day,
                holiday,
                yday,
                v[origin],
                at(v, origin - 1),
                at(v, j - 24),
                at(v, j - WEEK),
                self.usual[week],
                busy,
            ]
            if weather:
                code = at(s.weather, j)
                row += [
                    at(s.temp_c, j),
                    at(s.rain_mm, j),
                    at(s.snow_mm, j),
                    at(s.clouds, j),
                    code if code >= 0 else np.nan,
                ]
            out.append(row)
        return np.array(out, dtype=float)


def examples(series: Series, usual: np.ndarray, origins: np.ndarray, weather: bool):
    """Rows for each origin and horizon whose target hour was counted.

    Returns the features, the counts, and for each row its origin and horizon.
    """
    grid = Grid(series, usual)
    v = series.volume
    rows, targets, where = [], [], []
    for origin in origins:
        if np.isnan(v[origin]):
            continue
        block = grid.rows(int(origin), weather)
        for h in range(1, HORIZON + 1):
            j = origin + h
            if j >= len(v) or np.isnan(v[j]):
                continue
            rows.append(block[h - 1])
            targets.append(v[j])
            where.append((origin, h))
    width = len(names(weather))
    return (
        np.array(rows, dtype=float).reshape(-1, width),
        np.array(targets),
        np.array(where, dtype=int).reshape(-1, 2),
    )
