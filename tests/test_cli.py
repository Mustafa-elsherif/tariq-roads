import io

import pytest

from tariq.cli import main


@pytest.fixture
def folder(source):
    return str(source.parent)


def run(*args):
    out = io.StringIO()
    code = main(list(args), out=out)
    return code, out.getvalue()


def test_forecast_prints_24_hours(folder):
    code, text = run("--data", folder, "forecast", "2018-06-14 06:00")
    lines = text.splitlines()
    assert code == 0 and len(lines) == 26
    assert lines[2].startswith("2018-06-14 07")


def test_forecast_outside_the_file_fails(folder, capsys):
    code, _ = run("--data", folder, "forecast", "2031-01-01 00:00")
    assert code == 1 and "outside" in capsys.readouterr().err


def test_drops_lists_the_april_storm_first(folder):
    code, text = run("--data", folder, "drops", "--top", "3")
    lines = text.splitlines()
    assert code == 0 and len(lines) == 4
    assert lines[1].startswith("2018-04-14")


def test_a_missing_file_says_what_to_do(tmp_path):
    with pytest.raises(SystemExit, match="tariq fetch"):
        main(["--data", str(tmp_path), "forecast", "2018-01-01 00:00"])
