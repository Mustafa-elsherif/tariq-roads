# Contributing

```bash
pip install -e ".[dev]"
tariq fetch
pytest
ruff check . && ruff format --check .
/usr/bin/env python tests/browser_smoke.py     # needs Playwright and Chrome
```

Judge a change on the validation year (October 2016 to September 2017). The test year is for the final report; the CI repeats the backtest and fails if a number moves by more than 1%.

If you change the features or the trees, change `docs/tariq.js` to match: `tests/test_browser_model.py` makes Node and Python agree on every forecast.
