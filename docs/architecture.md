# Architecture

```
pinned CSV ──► data.py ──► clean.py ──► features.py ──► forecast.py ──► trees.py ──► model.json
 (SHA-256)     parse,       hourly grid,  24 rows per     baselines,       JSON trees,      │
               check hash   faults fixed  origin hour     quantile trees,  checked on load  │
                                                          conformal range                   │
                                                                                            ▼
                         cli.py ◄── predict.py ◄────────────────────────────────── same file
                         mcp.py ◄──┘    │                                                   │
                                     events.py (drops)                         docs/tariq.js (browser)
```

| Module | Job |
|---|---|
| `data.py` | Downloads the pinned file from a fixed commit, refuses it unless the SHA-256 matches, and parses it strictly |
| `clean.py` | One row per hour on a full grid; refuses impossible temperatures and rain; spreads holidays over their day; reports every fault |
| `features.py` | For an origin hour, 16 features for each of the next 24 hours: calendar, recent counts, the usual count for the hour of the week, how busy the last day was, and the hour's weather |
| `forecast.py` | The splits, four baselines, three quantile gradient-boosted tree models (10th, 50th, 90th percentiles) and the conformal margin |
| `trees.py` | Writes the trees as plain JSON and scores them without scikit-learn; refuses files whose trees point outside themselves |
| `predict.py` | Forecasts from the shipped file, the way the page does |
| `events.py` | Runs of hours far below the range, with the weather and holiday recorded |
| `cli.py` | `fetch`, `check`, `forecast`, `drops`, `serve` |
| `mcp.py` | A Model Context Protocol server over stdio, with no dependencies, for assistants |
| `docs/tariq.js` | The same features and trees in JavaScript; a test makes Node and Python agree |

## Why these choices

- **One model for all 24 horizons**, with the horizon as a feature, rather than 24 models. Hours ahead barely change the error, and one file is a third of the size.
- **Quantile trees plus a conformal margin.** The raw 10th–90th range held only 71.4% of validation counts; widening it by the 80th percentile of validation misses fixes the coverage without retraining.
- **Trees as JSON, not pickles.** A pickle can run code when loaded. The JSON file holds only numbers, is checked before use, and runs in a browser.
- **Thresholds kept exact.** Rounding a threshold that equals a training value sends that value the wrong way; a test guards it.
- **No pandas.** Everything is NumPy arrays on one hourly grid, so features are indexes, and the browser can repeat them exactly.
