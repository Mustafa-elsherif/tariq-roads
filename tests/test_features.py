from datetime import datetime, timedelta

import numpy as np

from tariq import features as f
from tariq.clean import build
from tariq.data import Row


def week_of_rows(start=datetime(2018, 1, 1), hours=24 * 15, holiday_day=None):
    rows = []
    for i in range(hours):
        when = start + timedelta(hours=i)
        name = "Test Day" if holiday_day and when.date() == holiday_day and when.hour == 0 else None
        rows.append(Row(when, 1000 + when.hour * 10, name, 280.0, 0.0, 0.0, 5, "Clear", ""))
    return build(rows)


def test_calendar_starts_on_the_right_weekday():
    s = week_of_rows()  # 2018-01-01 was a Monday
    hours, weekday, yday = f.calendar(s)
    assert (hours[0], weekday[0], yday[0]) == (0, 0, 1)
    assert (hours[30], weekday[30], yday[30]) == (6, 1, 2)


def test_profile_ignores_holidays():
    s = week_of_rows(holiday_day=datetime(2018, 1, 8).date())
    s.volume[24 * 7 : 24 * 8] = 0  # the holiday Monday was empty
    usual = f.profile(s, len(s))
    assert usual[5] == 1050


def test_examples_never_look_past_the_origin():
    s = week_of_rows()
    usual = f.profile(s, len(s))
    origin = 24 * 10
    x, y, where = f.examples(s, usual, np.array([origin]), weather=False)
    assert x.shape == (24, len(f.BASE)) and (where[:, 0] == origin).all()
    names = f.BASE
    for row, (_, h) in zip(x, where, strict=True):
        assert row[names.index("day_before")] == s.volume[origin + h - 24]
        assert origin + h - 24 <= origin
    s.volume[origin + 1 :] = 7777  # changing the future must not change the inputs
    x2, _, _ = f.examples(s, usual, np.array([origin]), weather=False)
    assert np.array_equal(x, x2)


def test_missing_targets_and_origins_are_skipped():
    s = week_of_rows()
    usual = f.profile(s, len(s))
    s.volume[24 * 10 + 3] = np.nan
    x, _, _ = f.examples(s, usual, np.array([24 * 10]), weather=True)
    assert len(x) == 23 and x.shape[1] == len(f.names(True))
    s.volume[24 * 11] = np.nan
    assert len(f.examples(s, usual, np.array([24 * 11]), weather=True)[0]) == 0


def test_level_is_one_on_an_ordinary_day():
    s = week_of_rows()
    usual = f.profile(s, len(s))
    assert f.level(s, usual, f.hour_of_week(s), 24 * 10) == 1.0
