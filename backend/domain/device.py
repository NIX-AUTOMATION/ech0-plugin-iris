"""One Iris, as ECH0 knows it: how it behaves, what it said of itself, what is on its glass and what it is asked to do.
Plain data: whoever keeps it (adapters/devices.py) has the clock and the lock."""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from typing import Any

from .numbers import bounded, is_number
from .settings import settle

NAME_MOST = 40
SAID = ("version", "battery", "power", "wifi", "lit", "free", "network")
SAID_MOST = 64
ORDERS_MOST = 16
HERE_S = 10.0           # between two questions of a device that listens; each one stays open up to 25 s
LAST_MOMENT = 4e9       # a time after this one is no time


def parts(version: object) -> tuple[int, ...]:
    """A version as numbers, to compare two."""
    return tuple(int(p) if p.isascii() and p.isdigit() else 0 for p in str(version or "0")[:SAID_MOST].split("."))


def said(given: object) -> dict[str, Any]:
    """What it may tell of itself."""
    return {key: value for key, value in (given.items() if isinstance(given, Mapping) else ())
            if key in SAID and (isinstance(value, (str, bool)) or is_number(value)) and len(str(value)) <= SAID_MOST}


def named(name: object) -> str:
    return " ".join(str(name or "").split())[:NAME_MOST]


class Device:
    def __init__(self, iris: str, kept: Mapping[str, Any] | None = None) -> None:
        kept = kept or {}
        self.iris = iris
        self.name = named(kept.get("name"))
        self.settings = settle(kept.get("settings"))
        self.said = said(kept.get("said"))                        # what it last told of itself
        self.at = bounded(kept.get("at"), 0, LAST_MOMENT, 0)      # and when (the clock's time)
        self.face = ""          # the plugin whose face is on; "" is where Iris starts, "@faces" its own home
        self.turn = ""          # the last touch that was carried
        self.language = "es"    # the one it asks in
        self.asking = 0         # questions open now
        self.question = 0       # the newest of them: an older one is of a line that broke, and gets nothing more
        self.heard = 0.0        # the last sign of it; this one and the next ones by the clock that never goes back
        self.drawn = ""         # the view it has, by its seal
        self.orders: deque[tuple[float, dict[str, Any]]] = deque(maxlen=ORDERS_MOST)
        self.shown: tuple[dict[str, Any], float] | None = None  # a view the AI puts on, and until when
        self.touched: dict[str, str] | None = None              # what was touched on it
        self.glass: bytes | None = None
        self.glass_of = ""      # the view that picture is of, by its seal
        self.glass_turn = 0
        self.watched = 0.0      # somebody has its page open, until then
        self.updating = 0.0     # it was sent for a newer program, and has until then to come back with it
        self.pages: Any = None  # where the person is in ECH0's own pages (features/screens)

    def kept(self) -> dict[str, Any]:
        """What has to outlive a restart."""
        return {"name": self.name, "settings": self.settings, "said": self.said, "at": self.at}

    @property
    def new(self) -> bool:
        """It says what it is, which its older programs do not: only then it knows a canvas, orders and settings."""
        return bool(self.said.get("version"))

    @property
    def whole(self) -> bool:
        """Its program can draw ECH0's own pages."""
        return parts(self.said.get("version")) >= (0, 5, 0)

    def here(self, now: float) -> bool:
        return self.asking > 0 or (self.heard > 0 and now - self.heard < HERE_S)

    def bars(self) -> int:
        """Of its wifi: 0 to 3."""
        wifi = self.said.get("wifi")
        return 0 if not isinstance(wifi, int) or wifi >= 0 else 3 if wifi >= -60 else 2 if wifi >= -72 else 1

    def gist(self) -> tuple[Any, ...]:
        """What the page shows of it: the strength of its wifi moves all the time, its bars do not."""
        return (*(self.said.get(key) for key in ("version", "battery", "power", "lit", "network")), self.bars())
