"""Backtest on the year to September 2018, which no choice was made on.

Writes docs/results.json and the shipped model, docs/model.json.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from tariq import clean, data, trees
from tariq import features as f
from tariq import forecast as F

ROOT = Path(__file__).resolve().parent.parent
TRAIN_STEP = 2  # every second origin hour; neighbouring origins share most of their rows


def mae(p, y):
    ok = ~np.isnan(p)
    return float(np.mean(np.abs(p[ok] - y[ok]))), float(ok.mean())


def by_day_bootstrap(errors: dict[str, np.ndarray], days: np.ndarray, rounds=1000, seed=11):
    """Intervals for mean errors, resampling whole test days so hours of one day move
    together."""
    rng = np.random.default_rng(seed)
    unique, index = np.unique(days, return_inverse=True)
    sums = {k: np.bincount(index, weights=v, minlength=len(unique)) for k, v in errors.items()}
    counts = np.bincount(index, minlength=len(unique))
    out = {k: [] for k in errors}
    for _ in range(rounds):
        pick = rng.integers(0, len(unique), len(unique))
        n = counts[pick].sum()
        for k in errors:
            out[k].append(sums[k][pick].sum() / n)
    return {
        k: [round(float(np.percentile(v, 2.5)), 1), round(float(np.percentile(v, 97.5)), 1)]
        for k, v in out.items()
    }


def main() -> dict:
    series = clean.build(data.read(data.fetch(ROOT / "data")))
    sp = F.split(series, step=TRAIN_STEP)
    usual = f.profile(series, int(sp.train[-1]) + 1)
    report = {
        "data": series.report,
        "split": {
            "train_origins_before": str(F.VALID_START - np.timedelta64(f.HORIZON, "h")),
            "valid": [str(F.VALID_START), str(F.TEST_START - np.timedelta64(f.HORIZON + 1, "h"))],
            "test": [str(F.TEST_START), str(series.times[-1])],
        },
    }
    results, shipped = {}, None
    for weather in (False, True):
        xt, yt, _ = f.examples(series, usual, sp.train, weather)
        xv, yv, _ = f.examples(series, usual, sp.valid, weather)
        xs, ys, where = f.examples(series, usual, sp.test, weather)
        models = F.fit(xt, yt)
        raw_valid = F.predict(models, xv)
        margin = F.widen(raw_valid, yv)
        raw_inside = float(np.mean((yv >= raw_valid[:, 0]) & (yv <= raw_valid[:, 2])))
        pred = F.apply(F.predict(models, xs), margin)
        results[weather] = (pred, ys, where, xs, margin, len(yt), len(yv), raw_inside)
        if weather:
            shipped = trees.bundle(models, f.names(True), usual, margin)

    pred, y, where, x, margin, n_train, n_valid, raw_inside = results[True]
    plain = results[False][0]
    days = (series.times[where[:, 0]] + np.timedelta64(1, "h")).astype("datetime64[D]")
    rows = {
        "Trees with the hour's weather": mae(pred[:, 1], y),
        "Trees without weather": mae(plain[:, 1], y),
    }
    rows.update({k: mae(v, y) for k, v in F.baselines(x).items()})
    best = min((k for k in rows if not k.startswith("Trees")), key=lambda k: rows[k][0])
    best_pred = F.baselines(x)[best]
    filled = np.where(np.isnan(best_pred), x[:, f.BASE.index("usual")], best_pred)
    inside = (y >= pred[:, 0]) & (y <= pred[:, 2])
    errors = {
        "weather": np.abs(pred[:, 1] - y),
        "plain": np.abs(plain[:, 1] - y),
        "best_baseline": np.abs(filled - y),
    }
    errors["weather_minus_baseline"] = errors["weather"] - errors["best_baseline"]
    errors["weather_minus_plain"] = errors["weather"] - errors["plain"]
    horizon = where[:, 1]
    holiday = x[:, f.BASE.index("holiday")] == 1
    weather_code = x[:, f.names(True).index("weather")]
    # The snow column is almost always zero in this file, so snow is read from the label.
    snow = weather_code == clean.SEVERITY.index("Snow")
    heavy = y >= 5500

    report["examples"] = {
        "train": n_train,
        "valid": n_valid,
        "test": int(len(y)),
        "test_days": int(len(np.unique(days))),
    }
    report["test"] = {
        "mean_abs_error": {k: round(v[0], 1) for k, v in rows.items()},
        "share_with_a_forecast": {k: round(v[1], 4) for k, v in rows.items()},
        "best_baseline": best,
        "error_vs_mean_count": round(float(errors["weather"].sum() / y.sum()), 4),
        "ci95_by_day": by_day_bootstrap(errors, days),
        "range": {
            "coverage_asked": 0.8,
            "inside": round(float(inside.mean()), 4),
            "mean_width": round(float(np.mean(pred[:, 2] - pred[:, 0])), 1),
            "margin_from_validation": round(margin, 1),
            "validation_inside_before_widening": round(raw_inside, 4),
        },
        "by_horizon": {
            "hours_ahead": list(range(1, f.HORIZON + 1)),
            "trees": [
                round(float(errors["weather"][horizon == h].mean()), 1)
                for h in range(1, f.HORIZON + 1)
            ],
            "best_baseline": [
                round(float(errors["best_baseline"][horizon == h].mean()), 1)
                for h in range(1, f.HORIZON + 1)
            ],
            "inside_range": [
                round(float(inside[horizon == h].mean()), 3) for h in range(1, f.HORIZON + 1)
            ],
        },
        "holidays": {
            "hours": int(holiday.sum()),
            "trees": round(float(errors["weather"][holiday].mean()), 1),
            "best_baseline": round(float(errors["best_baseline"][holiday].mean()), 1),
            "ordinary_days_trees": round(float(errors["weather"][~holiday].mean()), 1),
        },
        "snow": {
            "hours": int(snow.sum()),
            "trees_with_weather": round(float(errors["weather"][snow].mean()), 1),
            "trees_without_weather": round(float(errors["plain"][snow].mean()), 1),
            "count_vs_forecast_without_weather": round(
                float((y[snow] - plain[snow, 1]).sum() / plain[snow, 1].sum()), 4
            ),
        },
        "by_weather": {
            clean.SEVERITY[int(k)]: {
                "hours": int((weather_code == k).sum()),
                "count_vs_forecast_without_weather": round(
                    float(
                        (y[weather_code == k] - plain[weather_code == k, 1]).sum()
                        / plain[weather_code == k, 1].sum()
                    ),
                    4,
                ),
            }
            for k in np.unique(weather_code[~np.isnan(weather_code)])
            if (weather_code == k).sum() >= 50
        },
        "heavy_hours": {
            "threshold": 5500,
            "hours": int(heavy.sum()),
            "caught_by_middle": round(float((pred[heavy, 1] >= 5500).mean()), 3),
            "false_alarms": int(((pred[:, 1] >= 5500) & ~heavy).sum()),
        },
    }
    out = ROOT / "docs" / "results.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    trees.save(shipped, ROOT / "docs" / "model.json")
    trees.save(shipped, ROOT / "src" / "tariq" / "model.json")
    return report


if __name__ == "__main__":
    started = time.time()
    print(json.dumps(main()["test"], indent=1))
    print(f"{time.time() - started:.0f} s", file=sys.stderr)
