"""The page's data: the test year's hours with their weather, drops and backtest figures."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from tariq import clean, data, events, predict
from tariq import forecast as F
from tariq.features import WEEK, Grid

ROOT = Path(__file__).resolve().parent.parent
HISTORY = WEEK + 48  # hours before the first test day that the features reach back to


def numbers(values, digits=1):
    return [None if np.isnan(v) else round(float(v), digits) for v in values]


def main() -> dict:
    series = clean.build(data.read(data.fetch(ROOT / "data")))
    payload = predict.shipped()
    results = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
    first = predict.index_of(series, F.TEST_START) - HISTORY
    span = slice(first, len(series))
    names = sorted({h for h in series.holiday[span] if h})
    page = {
        "start": str(series.times[first]),
        "test_start": str(F.TEST_START),
        "volume": numbers(series.volume[span], 0),
        "temp_c": numbers(series.temp_c[span], 2),  # as cleaned; rounding changes forecasts
        "rain_mm": numbers(series.rain_mm[span], 2),
        "snow_mm": numbers(series.snow_mm[span], 2),
        "clouds": numbers(series.clouds[span], 0),
        "weather": series.weather[span].tolist(),
        "weather_names": clean.SEVERITY,
        "holiday": [names.index(h) if h else -1 for h in series.holiday[span]],
        "holiday_names": names,
    }
    # Drops in the test year, from one forecast a day made at 23:00.
    grid = Grid(series, np.array(payload["usual"]))
    test = predict.index_of(series, F.TEST_START)
    origins = [
        i for i in range(test - 1, len(series) - 1) if series.times[i].astype(object).hour == 23
    ]
    pred = predict.many(series, payload, origins, grid).reshape(-1, 3)
    hours = (np.array(origins)[:, None] + np.arange(1, 25)).ravel()
    keep = hours < len(series)
    found = events.find(series.times[hours[keep]], series.volume[hours[keep]], pred[keep])
    page["drops"] = [
        {
            "start": str(d.start),
            "hours": d.hours,
            "expected": round(d.expected),
            "counted": round(d.counted),
            **events.context(series, d),
        }
        for d in found[:10]
    ]
    t = results["test"]
    page["results"] = {
        "mean_abs_error": t["mean_abs_error"],
        "best_baseline": t["best_baseline"],
        "ci95_by_day": t["ci95_by_day"],
        "range": t["range"],
        "by_horizon": t["by_horizon"],
        "holidays": t["holidays"],
        "by_weather": t["by_weather"],
        "error_vs_mean_count": t["error_vs_mean_count"],
        "test_days": results["examples"]["test_days"],
        "data": results["data"],
    }
    (ROOT / "docs" / "data.json").write_text(
        json.dumps(page, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    return page


if __name__ == "__main__":
    page = main()
    print(f"{len(page['volume'])} hours from {page['start']}, {len(page['drops'])} drops")
