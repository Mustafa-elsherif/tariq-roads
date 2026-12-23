from datetime import datetime

import pytest
from conftest import sample

from tariq.data import SHA256, digest, download, parse, read


def test_parse_reads_one_row():
    rows = parse(
        sample(["None,288.28,0.0,0.0,40,Clouds,scattered clouds,2012-10-02 09:00:00,5545"])
    )
    assert rows[0].time == datetime(2012, 10, 2, 9) and rows[0].volume == 5545
    assert rows[0].holiday is None and rows[0].clouds == 40


def test_holidays_keep_their_names():
    rows = parse(sample(["Labor Day,290,0,0,1,Clear,sky is clear,2013-09-02 00:00:00,1000"]))
    assert rows[0].holiday == "Labor Day"


def test_wrong_columns_and_short_lines_are_refused():
    with pytest.raises(ValueError, match="columns"):
        parse("a,b\n1,2\n")
    with pytest.raises(ValueError, match="line 2"):
        parse(sample(["None,288.28,0.0"]))


def test_only_pinned_hosts_are_fetched():
    with pytest.raises(ValueError, match="pinned"):
        download("http://example.com/file.csv")


def test_a_changed_file_is_refused(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text(sample([]))
    with pytest.raises(ValueError, match="hash"):
        read(path)


def test_the_real_file(source):
    rows = read(source)
    assert digest(source.read_bytes()) == SHA256
    assert len(rows) == 48_204
    assert rows[0].time == datetime(2012, 10, 2, 9) and rows[-1].time == datetime(2018, 9, 30, 23)
