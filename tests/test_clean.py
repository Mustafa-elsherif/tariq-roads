from datetime import datetime

import numpy as np

from tariq.clean import SEVERITY, build, gaps
from tariq.data import Row, read


def row(hour, volume=100, weather="Clear", temp=280.0, rain=0.0, holiday=None):
    return Row(datetime(2017, 1, 1, hour), volume, holiday, temp, rain, 0.0, 10, weather, "")


def test_repeated_hours_become_one_with_the_worst_weather():
    s = build([row(0), row(0, weather="Snow"), row(0, weather="Mist"), row(1)])
    assert len(s) == 2 and s.volume[0] == 100
    assert SEVERITY[s.weather[0]] == "Snow"
    assert s.report["repeated_lines"] == 2


def test_missing_hours_stay_missing():
    s = build([row(0), row(3)])
    assert len(s) == 4 and np.isnan(s.volume[1:3]).all()
    assert s.report["hours_missing"] == 2 and s.report["longest_gap_hours"] == 2


def test_impossible_readings_are_refused():
    s = build([row(0, temp=0.0), row(1, rain=9831.3)])
    assert np.isnan(s.temp_c[0]) and np.isnan(s.rain_mm[1])
    assert s.temp_c[1] == round(280 - 273.15, 2)


def test_a_holiday_covers_its_whole_day():
    s = build([row(0, holiday="New Years Day"), row(13), row(23)])
    assert set(s.holiday) == {"New Years Day"}


def test_gap_runs():
    assert gaps(np.array([True, False, False, True, False])) == [(1, 2), (4, 1)]
    assert gaps(np.array([True, True])) == []


def test_the_real_file(source):
    s = build(read(source))
    assert s.report["hours_recorded"] == 40_575
    assert s.report["hours_with_conflicting_counts"] == 0
    assert s.report["longest_gap_starts"] == "2014-08-08T02"
    assert np.nanmin(s.temp_c) > -40
