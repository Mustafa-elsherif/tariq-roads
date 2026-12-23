import numpy as np

from tariq.events import find


def hours(n):
    return np.datetime64("2018-01-01T00", "h") + np.arange(n).astype("timedelta64[h]")


def flat(n, low=900.0, mid=1000.0, high=1100.0):
    return np.column_stack([np.full(n, low), np.full(n, mid), np.full(n, high)])


def test_a_long_deep_drop_is_found():
    counted = np.full(10, 1000.0)
    counted[3:6] = 200
    drops = find(hours(10), counted, flat(10))
    assert len(drops) == 1
    d = drops[0]
    assert d.hours == 3 and d.start == hours(10)[3] and d.missing == 2400
    assert np.isclose(d.share, 0.8)


def test_single_hours_and_shallow_drops_are_ignored():
    counted = np.full(10, 1000.0)
    counted[2] = 100
    counted[5:8] = 850  # below the low end, but only 15% short
    assert find(hours(10), counted, flat(10)) == []


def test_a_missing_hour_ends_a_run_and_drops_are_ranked():
    counted = np.full(12, 1000.0)
    counted[0:2] = 0
    counted[4:9] = 100
    counted[6] = np.nan
    drops = find(hours(12), counted, flat(12))
    assert [d.hours for d in drops] == [2, 2, 2]
    assert drops[0].missing >= drops[-1].missing


def test_a_run_at_the_end_is_kept():
    counted = np.full(5, 1000.0)
    counted[3:] = 0
    assert find(hours(5), counted, flat(5))[0].hours == 2


def test_context_names_the_weather_most_hours_had():
    from datetime import datetime, timedelta

    from tariq.clean import build
    from tariq.data import Row
    from tariq.events import Drop, context

    labels = ["Snow"] * 5 + ["Thunderstorm"]
    rows = [
        Row(datetime(2018, 4, 14) + timedelta(hours=i), 100, None, 270.0, 0.0, 0.0, 90, w, "")
        for i, w in enumerate(labels)
    ]
    s = build(rows)
    drop = Drop(s.start, 6, 600.0, 100.0)
    assert context(s, drop) == {"weather": "Snow", "holiday": ""}
