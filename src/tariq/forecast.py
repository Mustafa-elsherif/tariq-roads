"""Day-ahead forecasts: three baselines, quantile trees, and a range checked on held-out days."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from . import features as f
from .clean import Series

QUANTILES = (0.1, 0.5, 0.9)
# Origins are split by date: train before October 2016, validation the year to September
# 2017, test the year to September 2018. A day of origins is dropped at each boundary so no
# target hour falls in the next period.
VALID_START = np.datetime64("2016-10-01T00", "h")
TEST_START = np.datetime64("2017-10-01T00", "h")


@dataclass(frozen=True)
class Split:
    train: np.ndarray
    valid: np.ndarray
    test: np.ndarray


def split(series: Series, step: int = 1) -> Split:
    times = series.times
    index = np.arange(len(series))
    gap = np.timedelta64(f.HORIZON, "h")
    train = index[times < VALID_START - gap]
    valid = index[(times >= VALID_START) & (times < TEST_START - gap)]
    test = index[times >= TEST_START]
    return Split(train[::step], valid, test)


def baselines(x: np.ndarray) -> dict[str, np.ndarray]:
    """Forecasts anyone could make without a model."""
    col = f.BASE.index
    return {
        "Same hour last week": x[:, col("week_before")],
        "Same hour yesterday": x[:, col("day_before")],
        "Usual for the hour of the week": x[:, col("usual")],
        "Usual, scaled by the last day": x[:, col("usual")]
        * np.nan_to_num(x[:, col("level")], nan=1.0),
    }


def model(quantile: float, seed: int = 0) -> HistGradientBoostingRegressor:
    # Hour, weekday and weather are treated as numbers: trees split them into any
    # groups they need, and the exported trees stay simple for the browser. Half the
    # trees of a 300-tree model cost 1 vehicle an hour of validation error and halve
    # the file the page loads.
    return HistGradientBoostingRegressor(
        loss="quantile",
        quantile=quantile,
        learning_rate=0.15,
        max_iter=150,
        max_leaf_nodes=31,
        min_samples_leaf=80,
        l2_regularization=1.0,
        random_state=seed,
    )


def fit(x: np.ndarray, y: np.ndarray) -> dict[float, HistGradientBoostingRegressor]:
    return {q: model(q).fit(x, y) for q in QUANTILES}


def predict(models, x: np.ndarray) -> np.ndarray:
    """Columns: low, middle, high; sorted so the range never crosses itself."""
    out = np.column_stack([models[q].predict(x) for q in QUANTILES])
    return np.clip(np.sort(out, axis=1), 0, None)


def widen(pred: np.ndarray, y: np.ndarray, coverage: float = 0.8) -> float:
    """Conformalized quantile regression: how far to push both ends out (or in) so that
    `coverage` of held-out counts fall inside."""
    score = np.maximum(pred[:, 0] - y, y - pred[:, 2])
    n = len(score)
    rank = min(int(np.ceil((n + 1) * coverage)) - 1, n - 1)
    return float(np.sort(score)[rank])


def apply(pred: np.ndarray, margin: float) -> np.ndarray:
    out = pred.copy()
    out[:, 0] = np.clip(out[:, 0] - margin, 0, None)
    out[:, 2] = out[:, 2] + margin
    return out
