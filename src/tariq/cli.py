"""tariq fetch | check | forecast WHEN | drops | serve."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from . import clean, data, events, predict
from .features import Grid


def load(folder: Path) -> clean.Series:
    path = folder / data.NAME
    if not path.exists():
        raise SystemExit(f"tariq: {path} is missing; run `tariq fetch` first")
    return clean.build(data.read(path))


def show_forecast(series, when: str, out) -> int:
    try:
        origin = predict.index_of(series, np.datetime64(when.replace(" ", "T"), "h"))
    except ValueError as error:
        print(f"tariq: {error}", file=sys.stderr)
        return 1
    pred = predict.day(series, predict.shipped(), origin)
    print(f"Forecast made at {series.times[origin]}, vehicles an hour westbound:", file=out)
    print(f"{'hour':<16} {'low':>6} {'middle':>7} {'high':>6} {'counted':>8}", file=out)
    for h, (low, mid, high) in enumerate(pred, start=1):
        j = origin + h
        when_h = series.start + np.timedelta64(j, "h")
        seen = series.volume[j] if j < len(series) else np.nan
        seen = "" if np.isnan(seen) else f"{seen:.0f}"
        print(
            f"{str(when_h).replace('T', ' '):<16} {low:6.0f} {mid:7.0f} {high:6.0f} {seen:>8}",
            file=out,
        )
    return 0


def show_drops(series, first: str, last: str, top: int, out) -> int:
    payload = predict.shipped()
    grid = Grid(series, np.array(payload["usual"]))
    times = series.times
    start = predict.index_of(series, np.datetime64(first, "h"))
    end = predict.index_of(series, np.datetime64(last, "h"))
    # One forecast a day, made at 23:00 for the next day, as a control room would.
    origins = [i for i in range(start, end) if times[i].astype(object).hour == 23]
    pred = predict.many(series, payload, origins, grid).reshape(-1, 3)
    hours = (np.array(origins)[:, None] + np.arange(1, 25)).ravel()
    keep = hours < len(series)
    pred = pred[keep]
    hours = hours[keep]
    found = events.find(times[hours], series.volume[hours], pred)
    head = f"{'start':<16} {'hours':>5} {'expected':>9} {'counted':>8} {'short':>6}  recorded"
    print(head, file=out)
    for d in found[:top]:
        seen = events.context(series, d)
        note = seen["weather"] + (f", {seen['holiday']}" if seen["holiday"] else "")
        line = (
            f"{str(d.start).replace('T', ' '):<16} {d.hours:5d} {d.expected:9.0f} "
            f"{d.counted:8.0f} {d.share:6.0%}  {note}"
        )
        print(line, file=out)
    return 0


def main(argv: list[str] | None = None, out=sys.stdout) -> int:
    parser = argparse.ArgumentParser(prog="tariq", description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"), help="folder of the file")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("fetch", help="download and check the pinned file")
    commands.add_parser("check", help="report the file's faults and compare a second copy")
    ahead = commands.add_parser("forecast", help="the 24 hours after an hour")
    ahead.add_argument("when", help='the last counted hour, such as "2018-06-14 06:00"')
    drops = commands.add_parser("drops", help="hours far below the forecast range")
    drops.add_argument("--from", dest="first", default="2017-10-01T00")
    drops.add_argument("--to", dest="last", default="2018-09-30T00")
    drops.add_argument("--top", type=int, default=10)
    commands.add_parser("serve", help="answer Model Context Protocol requests on stdin")
    args = parser.parse_args(argv)
    if args.action == "fetch":
        print(data.fetch(args.data), file=out)
        return 0
    series = load(args.data)
    if args.action == "check":
        report = dict(series.report)
        report["same_as_second_copy"] = data.same_as_second_copy(args.data / data.NAME)
        print(json.dumps(report, indent=2), file=out)
        return 0 if report["same_as_second_copy"] else 1
    if args.action == "serve":
        from .mcp import Server

        Server(series).serve()
        return 0
    if args.action == "forecast":
        return show_forecast(series, args.when, out)
    return show_drops(series, args.first, args.last, args.top, out)


if __name__ == "__main__":
    sys.exit(main())
