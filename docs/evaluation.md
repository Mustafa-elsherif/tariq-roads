# Evaluation

Every number here is on the test year, October 2017 to September 2018: 208,668 forecasts made from every counted hour, for each of the next 24 hours, over 365 days. Intervals are 95% bootstrap intervals that resample whole days, so the hours of one day move together. Run `python scripts/evaluate.py` to repeat it; the CI does, and compares the result within 1%.

## Against simple forecasts

| Forecast | Mean error, vehicles an hour |
|---|---|
| Trees, with the hour's weather | **205** [191–219] |
| Trees, without weather | 205 |
| Usual count for the hour of the week | 265 [242–288] |
| Usual count, scaled by the last 24 hours | 282 |
| Same hour last week | 343 |
| Same hour yesterday | 568 |

The trees cut the error by 60 vehicles an hour against the best simple forecast, an interval of 45 to 76. That is 6.2% of the traffic counted. The error grows slowly with the horizon, from 196 one hour ahead to 211 a day ahead, while the usual count stays at 265 whatever the horizon.

![Error by method and by hours ahead](results.png)

## Weather adds nothing on average

The model with the hour's actual weather, which no real forecaster has, is no better than the one without: the difference is 0 vehicles an hour, interval −2 to 2. On hours labelled snow it helps a little, 415 against 425, but snow hours still have errors twice the average.

Against the forecast without weather, snow hours carried 8.0% fewer vehicles, thunderstorms 3.4% fewer and rain 0.7% fewer. Clear hours carried 2.1% more: the test year was slightly busier than the training years, and the model, which has no trend, ran a little low.

## The range

The 80% range comes from three quantile models, widened by 42 vehicles on each side so that 80% of the validation year fell inside (conformalized quantile regression); before widening, it held 71.4%. In the test year 82.1% of counts fell inside, from 83.1% one hour ahead to 81.1% a day ahead. The range is 656 vehicles wide on average.

## Holidays and heavy hours

On holidays the error is 491, against 1,134 for the usual count, which expects a working day. On ordinary days it is 196.

Of forecasts for hours that turned out heavy, 5,500 vehicles or more, the middle forecast reached 5,500 in 91.4%. It also reached it 4,363 times for hours that were not heavy.

## Drops

Forecasting each day at 23:00 the evening before and looking for runs of hours below the range's low end, the largest shortfalls in the test year were:

| Start | Hours | Expected | Counted | Weather most hours had |
|---|---|---|---|---|
| Sat 14 Apr 2018, 05:00 | 23 | 67,179 | 26,343 | snow in 21 hours, one of thunder |
| Mon 22 Jan 2018, 08:00 | 14 | 59,911 | 33,380 | snow |
| Mon 5 Mar 2018, 06:00 | 20 | 77,824 | 51,768 | snow in 17 hours, one of thunder |
| Tue 3 Apr 2018, 06:00 | 16 | 78,421 | 57,577 | snow |
| Thu 11 Jan 2018, 06:00 | 18 | 80,916 | 60,355 | snow |

Eight of the ten largest fall on snowy days and two on the mornings of Thanksgiving and Independence Day, when traffic was even lower than the model expected for a holiday. The file has no record of crashes or closures, so these are leads, not findings.

## Limits

- One station, one direction. The model has never seen another road.
- No trend: a slow rise in traffic shows up as a bias of about 2%.
- Weather labels, not amounts. A blizzard and a flurry look the same.
- The page and the drops use the weather as it was recorded; a deployed system would use a weather forecast, which can only be worse.
