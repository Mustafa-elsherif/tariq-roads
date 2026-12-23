import numpy as np

from tariq import features as f
from tariq import forecast as F


def test_widen_reaches_the_asked_coverage():
    rng = np.random.default_rng(0)
    y = rng.normal(10, 1, 5000)  # counts are never negative, and the low end stops at zero
    pred = np.column_stack([np.full(5000, 9.5), np.full(5000, 10.0), np.full(5000, 10.5)])
    margin = F.widen(pred, y, 0.8)
    out = F.apply(pred, margin)
    inside = np.mean((y >= out[:, 0]) & (y <= out[:, 2]))
    assert abs(inside - 0.8) < 0.01 and margin > 0


def test_a_too_wide_range_is_narrowed():
    y = np.zeros(100)
    pred = np.column_stack([np.full(100, -5.0), np.zeros(100), np.full(100, 5.0)])
    assert F.widen(pred, y) < 0


def test_low_end_never_goes_below_zero():
    pred = np.array([[10.0, 20.0, 30.0]])
    assert F.apply(pred, 50)[0, 0] == 0


def test_baselines_read_the_right_columns():
    x = np.zeros((1, len(f.BASE)))
    x[0, f.BASE.index("week_before")] = 3
    x[0, f.BASE.index("usual")] = 10
    x[0, f.BASE.index("level")] = 1.2
    b = F.baselines(x)
    assert b["Same hour last week"][0] == 3 and np.isclose(
        b["Usual, scaled by the last day"][0], 12
    )


def test_predictions_are_ordered():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(600, 3))
    y = 100 + 10 * x[:, 0] + rng.normal(size=600)
    p = F.predict(F.fit(x, y), x)
    assert (np.diff(p, axis=1) >= 0).all() and (p >= 0).all()
