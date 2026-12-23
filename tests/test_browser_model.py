"""The page must forecast every hour exactly as Python does."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from tariq import predict
from tariq.features import Grid

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")


def test_page_and_package_agree(source):
    from tariq import clean, data

    series = clean.build(data.read(source))
    page = json.loads((ROOT / "docs" / "data.json").read_text())
    offset = predict.index_of(series, np.datetime64(page["start"], "h"))
    local = list(range(200, len(page["volume"]) - 1, 397)) + [len(page["volume"]) - 1]
    done = subprocess.run(
        ["node", str(ROOT / "tests" / "run_js.js")],
        input=json.dumps(
            {
                "model": str(ROOT / "docs" / "model.json"),
                "data": str(ROOT / "docs" / "data.json"),
                "origins": local,
            }
        ),
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    payload = predict.shipped()
    expected = predict.many(
        series, payload, [offset + i for i in local], Grid(series, np.array(payload["usual"]))
    )
    assert np.allclose(np.array(json.loads(done.stdout)), expected, atol=1e-6)


def test_the_two_shipped_copies_are_identical():
    assert (ROOT / "src" / "tariq" / "model.json").read_bytes() == (
        ROOT / "docs" / "model.json"
    ).read_bytes()
