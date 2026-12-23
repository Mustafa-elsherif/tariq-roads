import json

import numpy as np
import pytest

from tariq import forecast as F
from tariq import trees


@pytest.fixture(scope="module")
def fitted():
    rng = np.random.default_rng(3)
    x = rng.normal(size=(800, 4))
    x[rng.random(800) < 0.1, 2] = np.nan
    y = 500 + 80 * x[:, 0] - 30 * np.nan_to_num(x[:, 2]) + rng.normal(0, 5, 800)
    return F.fit(x, y), x


def test_exported_trees_score_like_scikit_learn(fitted):
    models, x = fitted
    payload = trees.check(trees.bundle(models, ("a", "b", "c", "d"), np.ones(168), 12.0))
    for q, model in zip(payload["quantiles"], payload["models"], strict=True):
        # Leaf values are rounded to a thousandth of a vehicle: 150 trees move a forecast
        # by at most 0.075.
        assert np.allclose(trees.score(model, x), models[q].predict(x), atol=0.08)


def test_thresholds_equal_to_training_values_route_the_same(fitted):
    models, x = fitted
    model = trees.export(models[0.5])
    exact = x[:5].copy()
    tree = model["trees"][0]
    node = next(i for i, left in enumerate(tree["left"]) if left != -1)
    exact[:, tree["feature"][node]] = tree["threshold"][node]
    assert np.allclose(trees.score(model, exact), models[0.5].predict(exact), atol=0.08)


def test_a_round_trip_through_a_file(fitted, tmp_path):
    models, x = fitted
    path = tmp_path / "m.json"
    trees.save(trees.bundle(models, ("a", "b", "c", "d"), np.ones(168), 1.0), path)
    assert trees.load(path)["margin"] == 1.0


def test_broken_files_are_refused(fitted):
    models, _ = fitted
    good = trees.bundle(models, ("a", "b", "c", "d"), np.ones(168), 1.0)
    for change in ("loop", "format", "profile"):
        bad = json.loads(json.dumps(good))
        if change == "loop":
            tree = bad["models"][0]["trees"][0]
            tree["left"][0] = 0  # a node that points at itself would never end
        elif change == "format":
            bad["format"] = "other"
        else:
            bad["usual"] = [1.0]
        with pytest.raises(ValueError):
            trees.check(bad)


def test_infinite_thresholds_become_numbers_json_can_hold():
    assert trees.bounded(float("inf")) == 1e300 and trees.bounded(-float("inf")) == -1e300
    assert trees.bounded(3.5) == 3.5
