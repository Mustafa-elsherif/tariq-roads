# Model card

**What it does.** Forecasts westbound vehicles an hour at one I-94 station between Minneapolis and St Paul, for each of the 24 hours after a counted hour, as a middle value and an 80% range.

**Model.** Three histogram gradient-boosted tree models (scikit-learn, quantile loss at 0.1, 0.5 and 0.9; 150 trees of up to 31 leaves, learning rate 0.15), sorted so the range never crosses, then widened by 42 vehicles on each side from the validation year.

**Inputs.** Hours ahead; hour, weekday, day of year and holiday of the target hour; the counts at the origin and the hour before; the counts 24 hours and a week before the target; the usual count for that hour of the week; how busy the last 24 hours were against usual; and the target hour's recorded temperature, rain, snow, cloud cover and weather label.

**Training data.** Origins from October 2012 to September 2016, every second hour: 249,229 forecasts.

**Results on the test year** (October 2017 to September 2018, 208,668 forecasts). Mean error 205 vehicles an hour, against 265 for the usual count for the hour of the week. 82.1% of counts inside the 80% range. Holiday error 491. Details in [evaluation.md](evaluation.md).

**Known weaknesses.**
- Snowstorms: the file gives labels, not amounts, so the worst storms are under-forecast by up to 60%.
- No trend: the test year ran about 2% above forecast on clear days.
- The weather inputs are the weather as it happened. With a real weather forecast, results can only be the same or worse; without any weather they are the same on average.
- One station. Do not use it for another road without retraining and testing there.

**Not for** operating roads, signals or emergency response.
