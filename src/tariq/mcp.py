"""A Model Context Protocol server over standard input and output, with no dependencies.

An assistant can ask for a day-ahead forecast, the usual count for an hour of the week, or
the largest drops in a period. Every argument is checked against a strict schema before
use, lines are capped in size, and the only data read is the pinned file.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

import numpy as np

from . import __version__, clean, events, predict
from .features import Grid

PROTOCOL = "2025-06-18"
MAX_LINE = 64_000
WHEN = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}(:00)?$")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

TOOLS = [
    {
        "name": "forecast_day",
        "description": "Vehicles an hour on I-94 westbound (Minneapolis-St Paul) for the 24 "
        "hours after a counted hour between 2012-10 and 2018-09, with an 80% range and the "
        "count that was recorded.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["when"],
            "properties": {
                "when": {"type": "string", "description": "last counted hour, YYYY-MM-DD HH:00"}
            },
        },
    },
    {
        "name": "usual_traffic",
        "description": "Median vehicles an hour on ordinary days for a weekday and hour.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["weekday", "hour"],
            "properties": {
                "weekday": {"type": "string", "enum": DAYS},
                "hour": {"type": "integer", "minimum": 0, "maximum": 23},
            },
        },
    },
    {
        "name": "find_drops",
        "description": "Runs of hours far below the forecast range between two dates, with "
        "the weather and holiday the file recorded. Leads to check, not known incidents.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["start", "end"],
            "properties": {
                "start": {"type": "string", "description": "YYYY-MM-DD"},
                "end": {"type": "string", "description": "YYYY-MM-DD"},
                "top": {"type": "integer", "minimum": 1, "maximum": 20},
            },
        },
    },
]


class Refused(ValueError):
    """An argument that does not fit the tool's schema."""


def check_args(tool: dict, args: Any) -> dict:
    schema = tool["inputSchema"]
    if not isinstance(args, dict):
        raise Refused("arguments must be an object")
    extra = set(args) - set(schema["properties"])
    if extra:
        raise Refused(f"unknown arguments: {sorted(extra)}")
    for name in schema["required"]:
        if name not in args:
            raise Refused(f"missing argument: {name}")
    for name, value in args.items():
        rule = schema["properties"][name]
        if rule["type"] == "string" and not (isinstance(value, str) and len(value) <= 40):
            raise Refused(f"{name} must be a short string")
        if rule["type"] == "integer":
            if isinstance(value, bool) or not isinstance(value, int):
                raise Refused(f"{name} must be an integer")
            if not rule["minimum"] <= value <= rule["maximum"]:
                raise Refused(f"{name} must be {rule['minimum']} to {rule['maximum']}")
        if "enum" in rule and value not in rule["enum"]:
            raise Refused(f"{name} must be one of {rule['enum']}")
    return args


def hour(series: clean.Series, text: str) -> int:
    if not WHEN.match(text):
        raise Refused("times look like 2018-06-14 06:00")
    try:
        return predict.index_of(series, np.datetime64(text[:13].replace(" ", "T"), "h"))
    except ValueError as error:
        raise Refused(str(error)) from None


class Server:
    def __init__(self, series: clean.Series):
        self.series = series
        self.payload = predict.shipped()
        self.grid = Grid(series, np.array(self.payload["usual"]))

    def forecast_day(self, when: str) -> dict:
        origin = hour(self.series, when)
        pred = predict.day(self.series, self.payload, origin, self.grid)
        rows = []
        for h, (low, mid, high) in enumerate(pred, start=1):
            j = origin + h
            seen = self.series.volume[j] if j < len(self.series) else np.nan
            rows.append(
                {
                    "hour": str(self.series.start + np.timedelta64(j, "h")),
                    "low": round(low),
                    "middle": round(mid),
                    "high": round(high),
                    "counted": None if np.isnan(seen) else int(seen),
                }
            )
        return {"made_at": str(self.series.times[origin]), "hours": rows}

    def usual_traffic(self, weekday: str, hour: int) -> dict:
        value = self.payload["usual"][DAYS.index(weekday) * 24 + hour]
        return {"weekday": weekday, "hour": hour, "vehicles": value}

    def find_drops(self, start: str, end: str, top: int = 5) -> dict:
        first = hour(self.series, start + " 00")
        last = hour(self.series, end + " 00")
        if not first < last or last - first > 24 * 400:
            raise Refused("end must come after start, within 400 days")
        times = self.series.times
        origins = [i for i in range(first - 1, last) if times[i].astype(object).hour == 23]
        pred = predict.many(self.series, self.payload, origins, self.grid).reshape(-1, 3)
        hours = (np.array(origins)[:, None] + np.arange(1, 25)).ravel()
        keep = (hours < len(self.series)) & (hours < last + 24)
        found = events.find(times[hours[keep]], self.series.volume[hours[keep]], pred[keep])
        return {
            "drops": [
                {
                    "start": str(d.start),
                    "hours": d.hours,
                    "expected": round(d.expected),
                    "counted": round(d.counted),
                    "short": round(d.share, 3),
                    **events.context(self.series, d),
                }
                for d in found[:top]
            ]
        }

    def handle(self, message: Any) -> dict | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return error(None, -32600, "not a JSON-RPC 2.0 request")
        ident, method = message.get("id"), message.get("method")
        if not isinstance(method, str):
            return error(ident, -32600, "a method is required")
        if "id" not in message:  # a notification gets no reply
            return None
        if method == "initialize":
            return reply(
                ident,
                {
                    "protocolVersion": PROTOCOL,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "tariq", "version": __version__},
                },
            )
        if method == "ping":
            return reply(ident, {})
        if method == "tools/list":
            return reply(ident, {"tools": TOOLS})
        if method != "tools/call":
            return error(ident, -32601, f"unknown method {method!r}")
        params = message.get("params")
        if not isinstance(params, dict):
            return error(ident, -32602, "params must be an object")
        tool = next((t for t in TOOLS if t["name"] == params.get("name")), None)
        if tool is None:
            return error(ident, -32602, "unknown tool")
        try:
            result = getattr(self, tool["name"])(**check_args(tool, params.get("arguments", {})))
        except Refused as refused:
            return reply(
                ident, {"isError": True, "content": [{"type": "text", "text": str(refused)}]}
            )
        return reply(
            ident,
            {
                "content": [{"type": "text", "text": json.dumps(result)}],
                "structuredContent": result,
            },
        )

    def serve(self, stdin=sys.stdin, stdout=sys.stdout) -> None:
        for line in stdin:
            if len(line) > MAX_LINE:
                answer = error(None, -32600, "message too large")
            else:
                try:
                    answer = self.handle(json.loads(line))
                except json.JSONDecodeError:
                    answer = error(None, -32700, "not valid JSON")
            if answer is not None:
                stdout.write(json.dumps(answer) + "\n")
                stdout.flush()


def reply(ident, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def error(ident, code: int, text: str) -> dict:
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": text}}
