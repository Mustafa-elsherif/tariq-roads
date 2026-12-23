"""The pinned source file: hourly traffic counts and weather, checked before any use.

The counts come from the Minnesota Department of Transportation's station 301 on I-94
westbound, between Minneapolis and St Paul, with weather from OpenWeatherMap (UCI
Machine Learning Repository, dataset 492, CC BY 4.0). The UCI site is not used here;
the same file is taken from a public GitHub copy at a fixed commit and checked against
a second, independent copy.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

NAME = "Metro_Interstate_Traffic_Volume.csv"
SOURCE = (
    "https://raw.githubusercontent.com/es2681/MN-Interstate-Traffic-Volumes/"
    f"b9801c93039a87fc896c6865377136a6abfcb51b/{NAME}"
)
SHA256 = "0411ba6c43127a29cefa4d8f39708b9d77979d9dcf895f2d212506fe947b673c"
SECOND = (
    "https://raw.githubusercontent.com/jamesrawlins1000/"
    "-Metro-Interstate-Traffic-Volume-Data-Set-/"
    f"2e861f6e12ef5835772689c86c0b3f2c9a3ed401/{NAME}.gz"
)
COLUMNS = [
    "holiday",
    "temp",
    "rain_1h",
    "snow_1h",
    "clouds_all",
    "weather_main",
    "weather_description",
    "date_time",
    "traffic_volume",
]
LIMIT = 8_000_000  # bytes; the file is 3.2 MB


@dataclass(frozen=True, slots=True)
class Row:
    """One line of the source file, as written there."""

    time: datetime
    volume: int
    holiday: str | None
    temp_k: float
    rain_mm: float
    snow_mm: float
    clouds: int
    weather: str
    detail: str


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def download(url: str) -> bytes:
    if not url.startswith("https://raw.githubusercontent.com/"):
        raise ValueError("only the pinned GitHub copies are fetched")
    with urllib.request.urlopen(url, timeout=60) as reply:  # noqa: S310 - fixed https URL
        raw = reply.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("the download is larger than the source file can be")
    return raw


def fetch(folder: Path) -> Path:
    """Download the pinned file once and refuse it unless its hash matches."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / NAME
    if path.exists() and digest(path.read_bytes()) == SHA256:
        return path
    raw = download(SOURCE)
    if digest(raw) != SHA256:
        raise ValueError("the downloaded file does not match the pinned hash")
    partial = path.with_suffix(".part")
    partial.write_bytes(raw)
    partial.replace(path)
    return path


def same_as_second_copy(path: Path) -> bool:
    """The second copy is compressed and may differ in line endings, not in content."""
    other = gzip.decompress(download(SECOND)).replace(b"\r", b"")
    return digest(other) == digest(path.read_bytes().replace(b"\r", b""))


def parse(text: str) -> list[Row]:
    reader = csv.reader(io.StringIO(text))
    if next(reader) != COLUMNS:
        raise ValueError("unexpected columns")
    rows = []
    for line, cells in enumerate(reader, start=2):
        if len(cells) != len(COLUMNS):
            raise ValueError(f"line {line} has {len(cells)} cells")
        holiday, temp, rain, snow, clouds, weather, detail, when, volume = cells
        rows.append(
            Row(
                time=datetime.fromisoformat(when),
                volume=int(volume),
                holiday=None if holiday == "None" else holiday,
                temp_k=float(temp),
                rain_mm=float(rain),
                snow_mm=float(snow),
                clouds=int(clouds),
                weather=weather,
                detail=detail,
            )
        )
    return rows


def read(path: Path) -> list[Row]:
    raw = path.read_bytes()
    if digest(raw) != SHA256:
        raise ValueError(f"{path} does not match the pinned hash")
    return parse(raw.decode("utf-8"))
