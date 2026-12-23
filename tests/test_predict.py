import numpy as np
import pytest

from tariq import clean, data, predict, trees
from tariq import features as f
from tariq import forecast as F


@pytest.fixture(scope="module")
def series(request):
    path = request.config.rootpath / "data" / data.NAME
    if not path.exists():
        pytest.skip("the source file has not been downloaded")
    return clean.build(data.read(path))


def test_the_shipped_file_loads():
    payload = predict.shipped()
    assert payload["features"] == list(f.names(True)) and len(payload["models"]) == 3


def test_a_day_matches_the_backtest_rows(series):
    payload = predict.shipped()
    origin = predict.index_of(series, np.datetime64("2018-03-06T23"))
    pred = predict.day(series, payload, origin)
    assert pred.shape == (24, 3) and (np.diff(pred, axis=1) >= 0).all()
    x, _, where = f.examples(series, np.array(payload["usual"]), np.array([origin]), True)
    raw = np.column_stack([trees.score(m, x) for m in payload["models"]])
    expected = F.apply(np.clip(np.sort(raw, axis=1), 0, None), payload["margin"])
    assert np.allclose(pred[where[:, 1] - 1], expected)


def test_forecasts_run_past_the_last_hour(series):
    pred = predict.day(series, predict.shipped(), len(series) - 1)
    assert np.isfinite(pred).all()


def test_times_outside_the_series_are_refused(series):
    with pytest.raises(ValueError, match="outside"):
        predict.index_of(series, np.datetime64("2030-01-01T00"))
