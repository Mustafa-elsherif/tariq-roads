"""Gradient-boosted trees as plain JSON, run the same way in Python and in the browser."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

FORMAT = "tariq-trees-1"


def bounded(t: float) -> float:
    """JSON has no infinity. A split that sends every number left has an infinite threshold;
    any number above all real counts and readings routes the same way."""
    return float(np.clip(t, -1e300, 1e300))


def export(model: HistGradientBoostingRegressor) -> dict:
    trees = []
    for (predictor,) in model._predictors:
        nodes = predictor.nodes
        leaf = nodes["is_leaf"].astype(bool)
        trees.append(
            {
                "feature": np.where(leaf, -1, nodes["feature_idx"].astype(int)).tolist(),
                # A threshold can equal a value seen in training, so it is kept exact.
                "threshold": [
                    0 if z else bounded(float(t))
                    for t, z in zip(nodes["num_threshold"], leaf, strict=True)
                ],
                "left": np.where(leaf, -1, nodes["left"].astype(int)).tolist(),
                "right": np.where(leaf, -1, nodes["right"].astype(int)).tolist(),
                "value": [
                    round(float(v), 3) if z else 0
                    for v, z in zip(nodes["value"], leaf, strict=True)
                ],
                "missing_left": nodes["missing_go_to_left"].astype(int).tolist(),
            }
        )
    return {"baseline": float(np.ravel(model._baseline_prediction)[0]), "trees": trees}


def bundle(models: dict, names: tuple[str, ...], usual: np.ndarray, margin: float) -> dict:
    return {
        "format": FORMAT,
        "features": list(names),
        "quantiles": sorted(models),
        "usual": [round(float(v), 1) for v in usual],
        "margin": round(margin, 1),
        "models": [export(models[q]) for q in sorted(models)],
    }


def check(payload: dict) -> dict:
    """Refuse a file whose trees point outside themselves, before any use."""
    if payload.get("format") != FORMAT or not isinstance(payload.get("models"), list):
        raise ValueError("not a tree file")
    width = len(payload["features"])
    if len(payload["usual"]) != 168 or len(payload["models"]) != len(payload["quantiles"]):
        raise ValueError("the profile or the models are the wrong size")
    for model in payload["models"]:
        for tree in model["trees"]:
            size = len(tree["value"])
            lists = [tree[k] for k in ("feature", "threshold", "left", "right", "missing_left")]
            if size == 0 or any(len(x) != size for x in lists):
                raise ValueError("a tree's lists differ in length")
            for i in range(size):
                if tree["left"][i] == -1:
                    continue
                if not (
                    0 <= tree["feature"][i] < width
                    and i < tree["left"][i] < size
                    and i < tree["right"][i] < size
                ):
                    # Children always come later, so walking a tree always ends.
                    raise ValueError("a tree points outside itself")
    return payload


def score(model: dict, x: np.ndarray) -> np.ndarray:
    """One model's predictions, without scikit-learn: every row walks a tree together."""
    out = np.full(len(x), model["baseline"])
    rows = np.arange(len(x))
    for tree in model["trees"]:
        arrays = tree.get("_arrays")
        if arrays is None:  # convert once and keep, since a file is scored many times
            arrays = tuple(
                np.asarray(tree[k])
                for k in ("feature", "threshold", "left", "right", "missing_left", "value")
            )
            tree["_arrays"] = arrays
        feature, threshold, left, right, missing_left, value = arrays
        node = np.zeros(len(x), dtype=int)
        while True:
            inner = left[node] != -1
            if not inner.any():
                break
            at = node[inner]
            v = x[rows[inner], feature[at]]
            go_left = np.where(np.isnan(v), missing_left[at] == 1, v <= threshold[at])
            node[inner] = np.where(go_left, left[at], right[at])
        out += value[node]
    return out


def save(payload: dict, path: Path) -> None:
    clean = {
        **payload,
        "models": [
            {
                **m,
                "trees": [
                    {k: v for k, v in t.items() if not k.startswith("_")} for t in m["trees"]
                ],
            }
            for m in payload["models"]
        ],
    }
    path.write_text(
        json.dumps(clean, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8"
    )


def load(path: Path) -> dict:
    return check(json.loads(path.read_text(encoding="utf-8")))
