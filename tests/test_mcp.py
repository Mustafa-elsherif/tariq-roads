import io
import json
import subprocess
import sys

import pytest

from tariq import clean, data
from tariq.mcp import TOOLS, Server, check_args


@pytest.fixture(scope="module")
def server(request):
    path = request.config.rootpath / "data" / data.NAME
    if not path.exists():
        pytest.skip("the source file has not been downloaded")
    return Server(clean.build(data.read(path)))


def call(server, name, arguments, ident=1):
    return server.handle(
        {
            "jsonrpc": "2.0",
            "id": ident,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    )["result"]


def test_handshake_and_tool_list(server):
    hello = server.handle({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}})
    assert hello["result"]["serverInfo"]["name"] == "tariq"
    names = [
        t["name"]
        for t in server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"][
            "tools"
        ]
    ]
    assert names == ["forecast_day", "usual_traffic", "find_drops"]
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_forecast_day(server):
    out = call(server, "forecast_day", {"when": "2018-06-14 06:00"})["structuredContent"]
    assert len(out["hours"]) == 24 and out["hours"][0]["hour"] == "2018-06-14T07"
    first = out["hours"][0]
    assert first["low"] <= first["middle"] <= first["high"] and first["counted"] == 6438


def test_usual_and_drops(server):
    usual = call(server, "usual_traffic", {"weekday": "Monday", "hour": 7})["structuredContent"]
    assert usual["vehicles"] > 5000
    drops = call(server, "find_drops", {"start": "2018-04-01", "end": "2018-04-30", "top": 2})
    assert drops["structuredContent"]["drops"][0]["start"] == "2018-04-14T05"


@pytest.mark.parametrize(
    "name, arguments, text",
    [
        ("forecast_day", {"when": "tomorrow"}, "times look like"),
        ("forecast_day", {"when": "2031-01-01 00:00"}, "outside"),
        ("forecast_day", {"when": "2018-01-01 00", "extra": 1}, "unknown arguments"),
        ("usual_traffic", {"weekday": "Funday", "hour": 7}, "one of"),
        ("usual_traffic", {"weekday": "Monday", "hour": 24}, "0 to 23"),
        ("usual_traffic", {"weekday": "Monday", "hour": True}, "integer"),
        ("find_drops", {"start": "2018-04-30", "end": "2018-04-01"}, "after start"),
        ("find_drops", {"start": "2013-01-01", "end": "2018-01-01"}, "400 days"),
    ],
)
def test_bad_arguments_are_refused_as_tool_errors(server, name, arguments, text):
    out = call(server, name, arguments)
    assert out["isError"] and text in out["content"][0]["text"]


def test_protocol_errors(server):
    assert server.handle([1, 2])["error"]["code"] == -32600
    assert server.handle({"jsonrpc": "2.0", "id": 3, "method": "x"})["error"]["code"] == -32601
    bad = server.handle(
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "rm"}}
    )
    assert bad["error"]["code"] == -32602


def test_serve_reads_lines_and_rejects_huge_ones(server):
    lines = (
        "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}),
                "{not json",
                "x" * 70_000,
            ]
        )
        + "\n"
    )
    out = io.StringIO()
    server.serve(io.StringIO(lines), out)
    answers = [json.loads(line) for line in out.getvalue().splitlines()]
    assert answers[0]["result"] == {}
    assert answers[1]["error"]["code"] == -32700 and "large" in answers[2]["error"]["message"]


def test_schema_check_alone():
    tool = TOOLS[1]
    assert check_args(tool, {"weekday": "Sunday", "hour": 0}) == {"weekday": "Sunday", "hour": 0}


def test_a_real_process_answers(source):
    request = json.dumps({"jsonrpc": "2.0", "id": 9, "method": "tools/list"}) + "\n"
    done = subprocess.run(
        [sys.executable, "-m", "tariq.cli", "--data", str(source.parent), "serve"],
        input=request,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    assert json.loads(done.stdout)["id"] == 9
