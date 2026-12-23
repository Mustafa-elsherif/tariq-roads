"""Forecasts from the shipped tree file, the same way the page makes them."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

import numpy as np

from . import trees
from .clean import Series
from .features import Grid


def shipped() -> dict:
    """The model file packaged with the code."""
    with resources.as_file(resources.files("tariq") / "model.json") as path:
        return trees.load(Path(path))


def many(series: Series, payload: dict, origins, grid: Grid | None = None) -> np.ndarray:
    """Low, middle and high counts for the 24 hours after each origin: shape (n, 24, 3)."""
    grid = grid or Grid(series, np.array(payload["usual"]))
    weather = len(payload["features"]) > 11
    x = np.concatenate([grid.rows(int(o), weather) for o in origins])
    pred = np.column_stack([trees.score(m, x) for m in payload["models"]])
    pred = np.clip(np.sort(pred, axis=1), 0, None)
    pred[:, 0] = np.clip(pred[:, 0] - payload["margin"], 0, None)
    pred[:, 2] += payload["margin"]
    return pred.reshape(len(origins), 24, 3)


def day(series: Series, payload: dict, origin: int, grid: Grid | None = None) -> np.ndarray:
    """Low, middle and high counts for the 24 hours after `origin`."""
    return many(series, payload, [origin], grid)[0]


def index_of(series: Series, when: np.datetime64) -> int:
    i = int((np.datetime64(when, "h") - series.start).astype(int))
    if not 0 <= i < len(series):
        raise ValueError(f"{when} is outside {series.times[0]} to {series.times[-1]}")
    return i
