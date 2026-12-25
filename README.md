# Tariq · طريق

Forecasts hourly traffic on a city highway a day ahead, with a range that holds four times in five, and finds the drops that the calendar and the weather do not explain.

[![ci](https://github.com/Mustafa-elsherif/tariq-roads/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/tariq-roads/actions/workflows/ci.yml)
[![security](https://github.com/Mustafa-elsherif/tariq-roads/actions/workflows/security.yml/badge.svg)](https://github.com/Mustafa-elsherif/tariq-roads/actions/workflows/security.yml)
[![licence](https://img.shields.io/badge/licence-MIT-ffd166)](LICENSE)

Six years of hourly counts from I-94 westbound between Minneapolis and St Paul, cleaned and checked, train gradient-boosted quantile trees. The trees ship as plain JSON and run the same way in Python, in the browser and behind an MCP server that assistants can call.

[**Open the dashboard**](https://mustafa-elsherif.github.io/tariq-roads/) · [Evaluation](docs/evaluation.md) · [Model card](docs/model_card.md)

![The dashboard over I-94 at night, on 14 April 2018, the day of the blizzard: 61% fewer vehicles than expected](docs/images/dashboard.webp)

*Tariq* (طريق) is Arabic for a road. The dashboard is glass over the road it forecasts: evening traffic on I-94 in Minneapolis, sharp in the header and a blur of tail lights behind every panel. It is set in Overpass, a typeface drawn after the lettering of American highway signs, with Overpass Mono for the counts.

<p align="center"><img src="docs/images/phone.webp" width="300" alt="The dashboard on a phone"></p>

## Results

On the test year, October 2017 to September 2018, which no choice was made on:

![Error a day ahead. Vehicles an hour. Shorter is better.](docs/diagrams/results.webp)

| | |
|---|---|
| Mean error a day ahead | **205** vehicles an hour [191–219], against 265 for the usual count for the hour of the week |
| Inside the 80% range | 82.1% of counted hours |
| On holidays | 491, against 1,134 |
| Weather | adds nothing on average: the file records that it snowed, not how much |
| Largest unexplained drop | 14 April 2018, 23 hours of snow, 61% below forecast |

![Error by method and by hours ahead](docs/results.png)

The [evaluation](docs/evaluation.md) has the details and the limits.

## Run it

```bash
git clone https://github.com/Mustafa-elsherif/tariq-roads && cd tariq-roads
pip install .
tariq fetch                          # the pinned file, checked by SHA-256
tariq check                          # its faults, and a comparison with a second copy
tariq forecast "2018-06-14 06:00"    # the next 24 hours, with the counts recorded
tariq drops --top 10                 # the largest unexplained drops of the test year
python -m http.server --directory docs 8000    # the dashboard
```

To rebuild the model and the page from the source file:

```bash
pip install -e ".[dev]"
python scripts/evaluate.py    # trains, backtests and writes docs/model.json, about 30 s
python scripts/export.py      # the page's data
pytest
```

### For assistants

`tariq serve` speaks the Model Context Protocol over standard input and output, with no extra dependencies. It offers three tools, `forecast_day`, `usual_traffic` and `find_drops`, and checks every argument against a strict schema. For a desktop client:

```json
{ "mcpServers": { "tariq": { "command": "tariq", "args": ["--data", "/path/to/data", "serve"] } } }
```

## How it works

![How it works. Six years: Of hourly counts, with 7,629 repeats and 11,976 gaps found. 16 features: Only what is known at the moment of the forecast. Quantile trees: A middle value and two edges. Conformal range: Held 82.1% of hours. Unexplained drops: What neither calendar nor weather explains.](docs/diagrams/how-it-works.webp)

| Step | File |
|---|---|
| Pinned, checked source file | [`data.py`](src/tariq/data.py) |
| One row per hour; 7,629 repeated lines, 11,976 missing hours and impossible readings handled | [`clean.py`](src/tariq/clean.py) |
| 16 features for each of the next 24 hours, from what is known at the origin | [`features.py`](src/tariq/features.py) |
| Baselines, quantile trees and a conformal range | [`forecast.py`](src/tariq/forecast.py) |
| Trees as checked JSON, scored without scikit-learn | [`trees.py`](src/tariq/trees.py) |
| The same forecaster in the browser | [`docs/tariq.js`](docs/tariq.js) |
| Unexplained drops | [`events.py`](src/tariq/events.py) |
| MCP server | [`mcp.py`](src/tariq/mcp.py) |

See [architecture](docs/architecture.md), [data](docs/DATA.md), the [model card](docs/model_card.md) and [security](SECURITY.md).

## بالعربية

طريق يتوقع عدد السيارات في كل ساعة من الأربع والعشرين ساعة القادمة على الطريق السريع I-94 بين مينيابوليس وسانت بول، مع مدى يصدق أربع مرات من كل خمس. تعلم النموذج من ست سنوات من العدّ الساعي بعد تنظيفها وفحصها، وخطؤه 205 سيارة في الساعة مقابل 265 لأبسط توقع. الطقس لا يضيف شيئا في المتوسط لأن الملف يسجل أن الثلج تساقط ولا يسجل كميته، ولذلك أكبر الانخفاضات التي فاتته كانت عواصف ثلجية. النموذج يعمل بالطريقة نفسها في بايثون وفي المتصفح، ويمكن للمساعدات الذكية استدعاؤه عبر خادم MCP.

## Credits

Data: John Hogue, Metro Interstate Traffic Volume, UCI Machine Learning Repository (2019), CC BY 4.0, with counts from the Minnesota Department of Transportation and weather from OpenWeatherMap. Photograph: I-94 traffic by Tony Webster, CC BY 2.0. Typefaces: Overpass and Overpass Mono, SIL Open Font License. See [CREDITS.md](CREDITS.md). Code: MIT, Mustafa ElSherif.
