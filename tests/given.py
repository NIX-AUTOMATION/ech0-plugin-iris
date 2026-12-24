"""What the tests are made with: the plugin's folder, a picture, a face of a pretend plugin and a pretend device."""

import struct
import sys
import threading
import time
import zlib
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from ech0_plugin import errors
from ech0_plugin.testing import Harness

PLUGIN = Path(__file__).resolve().parents[1]
ME = {"iris": "iris-1", "language": "es"}
DOOR = {"who": "owner", "via": "panel", "click": True, "off_computer": False, "proof": "p"}
"""Who a call says it is when it comes from the person's own session, by ECH0's door."""


def part(name):
    """A module of the backend that runs now: the harness loads its own for each test."""
    return sys.modules[f"backend.{name}"]


def running(h, kind):
    """The object of the plugin that runs now that answers `device.do` (`Panel`) or `view.get` (`Glass`)."""
    import gc

    module = {"Panel": "features.panel.handler", "Glass": "features.glass.handler", "Devices": "adapters.devices"}[kind]
    found = [one for one in gc.get_objects() if type(one) is getattr(part(module), kind)]
    assert len(found) == 1, f"{len(found)} of {kind}"
    return found[0]


@contextmanager
def started(home):
    """The plugin on, with its clock standing still: a home that turned a minute in the middle of a test is another view."""
    with Harness(PLUGIN, home=home) as h:
        glass, now = running(h, "Glass"), datetime.now().replace(second=30)
        glass.now = glass.pages.now = lambda: now
        yield h


def png(wide=8, high=8):
    rows = b"".join(b"\0" + bytes((255, 80, 0, 255)) * wide for _ in range(high))

    def block(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 6, 0, 0, 0))
            + block(b"IDAT", zlib.compress(rows)) + block(b"IEND", b""))


def texts(answer):
    return [p.get("text") for p in answer["view"]["pieces"]]


def later(run):
    """`run` in a thread, started: (the thread, where its `answer` and how long it `took` will be)."""
    found = {}

    def go():
        start = time.monotonic()
        found["answer"] = run()
        found["took"] = time.monotonic() - start

    thread = threading.Thread(target=go)
    thread.start()
    time.sleep(0.3)
    return thread, found


class Counter:
    """A face as a person's plugin gives it."""

    def __init__(self, title="Contador"):
        self.n, self.title, self.broken, self.acts = 0, title, False, []

    def table(self):
        return {"describe": lambda: {"title": {"es": self.title, "en": "Counter"}}, "get": self.get, "act": self.act}

    def get(self, language="es"):
        if self.broken:
            raise errors.Failed("no")
        return {"pieces": [{"type": "text", "text": self.n, "size": "huge"}, {"type": "button", "text": "+", "do": "add"}]}

    def act(self, do, value="", language="es"):
        self.acts.append((do, value))
        self.n += 1


class Device:
    """Asks as the real one does: says what it has, does what comes."""

    SELF = {"version": "0.4.0", "battery": 80, "power": False, "wifi": -70, "lit": True, "free": 70, "network": "Attic"}

    def __init__(self, h, **said):
        self.h, self.said, self.seen, self.kept, self.view, self.done = h, {**self.SELF, **said}, "", "", None, []

    def ask(self, wait=0):
        got = self.h.call("nix.iris", 1, "view.get", {**ME, "seen": self.seen, "kept": self.kept, "device": self.said, "wait": wait})
        return self.take(got)

    def act(self, do, turn, value=""):
        return self.take(self.h.call("nix.iris", 1, "view.act", {**ME, "do": do, "turn": turn, "value": value}))

    def take(self, got):
        self.seen, self.view = got["seen"], got.get("view", self.view)
        self.kept = got.get("device", {}).get("kept", self.kept)
        self.done += got.get("orders", [])
        return got
