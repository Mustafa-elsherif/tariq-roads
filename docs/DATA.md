# Data

## Source

Metro Interstate Traffic Volume, by John Hogue, from the UCI Machine Learning Repository (dataset 492, CC BY 4.0). Hourly counts of westbound vehicles at the Minnesota Department of Transportation's automatic traffic recorder 301 on I-94, roughly midway between Minneapolis and St Paul, from 2 October 2012 to 30 September 2018. Hourly weather comes from OpenWeatherMap, and US holidays plus the Minnesota State Fair are marked.

The UCI site is not reachable from the build machines, so the same file is taken from a public GitHub copy:

| | |
|---|---|
| Copy used | `es2681/MN-Interstate-Traffic-Volumes`, commit `b9801c93039a87fc896c6865377136a6abfcb51b` |
| SHA-256 | `0411ba6c43127a29cefa4d8f39708b9d77979d9dcf895f2d212506fe947b673c` |
| Second copy | `jamesrawlins1000/-Metro-Interstate-Traffic-Volume-Data-Set-`, commit `2e861f6e12ef5835772689c86c0b3f2c9a3ed401`, compressed |

`tariq check` decompresses the second copy and confirms that, apart from line endings, it is byte for byte the same file. A third copy, in `chandanvaishnav/TrafficSense-Traffic-Analytics-Dashboard`, has the same hash as the first.

## What the file gets wrong, and what Tariq does

| Fault | Size | Handling |
|---|---|---|
| An hour with several weather reports repeats its count once per report | 7,629 of 48,204 lines | One row per hour; the counts never disagree. The worst weather reported decides the hour's label |
| Missing hours | 11,976 of 52,551 hours on the grid, in 2,588 gaps | Left missing. No count is invented; forecasts skip missing targets and treat missing inputs as unknown |
| A ten-month gap | 7,386 hours from 8 August 2014 | Left missing; it falls in the training years |
| Temperatures of 0 kelvin | 10 hours | Refused (below 200 K) |
| 9,831 mm of rain in one hour | 1 hour | Refused (above 100 mm) |
| Holidays marked only at midnight | 53 holiday days | Spread to the whole day |
| The snow column is almost always zero (largest value 0.51 mm) | | Kept, but snow is read from the weather label |

The last row matters most: the file says that it snowed, not how much. The model cannot tell a dusting from the April 2018 blizzard, so the largest drops it misses are snowstorms.

## Splits

| | Origins | Forecasts |
|---|---|---|
| Train | 2 October 2012 to 29 September 2016, every second hour | 249,229 |
| Validation | October 2016 to September 2017 | 206,113 |
| Test | October 2017 to September 2018 | 208,668 |

A day of origins is dropped before each boundary, so no target hour of one period lies in the next. Every choice of features, settings and the range's width was made on the training and validation years.
