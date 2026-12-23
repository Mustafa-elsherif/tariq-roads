"""Unexplained drops: runs of hours with far fewer vehicles than the low end of the range.

A drop the calendar and the weather do not explain is usually a crash, a closure or an
event. The file has no record of incidents, so these are leads to check, not findings.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Drop:
    start: np.datetime64
    hours: int
    expected: float  # vehicles the middle forecast expected over the run
    counted: float

    @property
    def missing(self) -> float:
        return self.expected - self.counted

    @property
    def share(self) -> float:
        return self.missing / self.expected if self.expected else 0.0


def context(series, drop: Drop) -> dict:
    """What the file itself recorded during a drop: the weather most of its hours had (the
    more severe on a tie) and any holiday. A single thunderstorm hour in a day of snow
    should not name the day."""
    from .clean import SEVERITY

    i = int((drop.start - series.start).astype(int))
    span = slice(i, i + drop.hours)
    codes = series.weather[span]
    seen = codes[codes >= 0]
    if len(seen):
        counts = np.bincount(seen, minlength=len(SEVERITY))
        worst = SEVERITY[int(np.flatnonzero(counts == counts.max())[-1])]
    else:
        worst = "not recorded"
    holiday = next((h for h in series.holiday[span] if h), "")
    return {"weather": worst, "holiday": holiday}


def find(
    times: np.ndarray,
    counted: np.ndarray,
    pred: np.ndarray,
    min_hours: int = 2,
    min_share: float = 0.25,
) -> list[Drop]:
    """Runs of consecutive hours below the range's low end, largest shortfall first.

    `times` must be consecutive hours; a missing count (NaN) ends a run.
    """
    below = (counted < pred[:, 0]) & ~np.isnan(counted)
    drops, start = [], None
    for i in range(len(below) + 1):
        if i < len(below) and below[i]:
            start = i if start is None else start
            continue
        if start is not None and i - start >= min_hours:
            span = slice(start, i)
            drop = Drop(
                times[start], i - start, float(pred[span, 1].sum()), float(counted[span].sum())
            )
            if drop.share >= min_share:
                drops.append(drop)
        start = None
    return sorted(drops, key=lambda d: -d.missing)
