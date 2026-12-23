"""Every Iris that came in: where it is, how it behaves, what it said of itself, what it is asked to do and the last
picture of its glass. What has to outlive a restart (its name, its settings) is one small file in the data folder."""

from __future__ import annotations

import json
import os
import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from ..domain import settings

DEVICES_MOST = 16
HERE_S = 10.0          # between two questions of a device that listens; each stays open up to 25 s
WATCHED_S = 600.0      # somebody has the page of the device open
ORDER_S = 20.0         # an order nobody took in this time is dropped: a restart an hour later helps nobody
UPDATE_S = 600.0
PICTURES_BYTES = 8_000_000
FIRMWARE = Path(__file__).resolve().parents[1] / "firmware.json"


def parts(version: object) -> tuple[int, ...]:
    return tuple(int(p) if p.isdigit() else 0 for p in str(version or "0").split("."))


class Device:
    def __init__(self, iris: str, kept: Mapping[str, Any] | None = None) -> None:
        kept = kept or {}
        self.iris = iris
        self.name = str(kept.get("name") or "")[:40]
        self.settings = settings.settle(kept.get("settings"))
        self.said: dict[str, Any] = dict(kept.get("said") or {})  # what it last told of itself
        self.at = float(kept.get("at") or 0)                       # and when (the clock's time)
        self.face = ""          # the plugin whose face is on; "" is where Iris starts, "@faces" its own home
        self.turn = ""          # the last touch that was carried
        self.language = "es"    # the one it asks in
        self.asking = 0         # questions open now
        self.question = 0       # the newest of them: an older one is of a line that broke, and gets nothing more
        self.heard = 0.0        # monotonic
        self.drawn = ""         # the view it has, by its seal
        self.orders: deque[tuple[float, dict[str, Any]]] = deque(maxlen=16)
        self.shown: tuple[dict[str, Any], float] | None = None  # a view the AI puts on for a while
        self.touched: dict[str, str] | None = None              # what was touched on it
        self.glass: bytes | None = None
        self.glass_of = ""
        self.glass_turn = 0
        self.watched = 0.0
        self.updating = 0.0
        self.state: Any = None  # where the person is in ECH0's own screens (features/screens)

    @property
    def new(self) -> bool:
        """It says what it is (0.4.0 on): only then it knows a canvas, orders and settings."""
        return bool(self.said.get("version"))

    @property
    def whole(self) -> bool:
        """0.5.0 on: it can draw ECH0's own screens."""
        return parts(self.said.get("version")) >= (0, 5, 0)

    @property
    def here(self) -> bool:
        return self.asking > 0 or (self.heard > 0 and time.monotonic() - self.heard < HERE_S)

    def gist(self) -> tuple[Any, ...]:
        """What the page shows of it: the strength of its wifi moves all the time, its bars do not."""
        return (*(self.said.get(key) for key in ("version", "battery", "power", "lit", "network")), self.bars())

    def bars(self) -> int:
        wifi = self.said.get("wifi")
        return 0 if not isinstance(wifi, int) or wifi >= 0 else 3 if wifi >= -60 else 2 if wifi >= -72 else 1


class Devices:
    def __init__(self, folder: Path, log: Any, told: Callable[[], None]) -> None:
        self.file = Path(folder) / "devices.json"
        self.log = log
        self.told = told                       # the page of ECH0 looks again
        self.changed = threading.Condition()   # every question that waits
        self.version = 0
        self.over = False
        self.leaving: dict[str, threading.Timer] = {}
        self.all: OrderedDict[str, Device] = OrderedDict()
        self.pictures: OrderedDict[str, bytes] = OrderedDict()
        for iris, kept in self._read().items():
            self.all[iris] = Device(iris, kept)
        try:
            self.firmware = json.loads(FIRMWARE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.firmware = {}

    # ---- the file ------------------------------------------------------------------------------------------------------

    def _read(self) -> dict[str, Any]:
        try:
            kept = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {k: v for k, v in kept.items() if isinstance(v, dict)} if isinstance(kept, dict) else {}

    def keep(self) -> None:
        with self.changed:
            text = json.dumps({d.iris: {"name": d.name, "settings": d.settings, "said": d.said, "at": d.at}
                               for d in self.all.values()}, ensure_ascii=False)
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            new = self.file.with_suffix(".new")
            new.write_text(text, encoding="utf-8")
            os.replace(new, self.file)
        except OSError as err:
            self.log.warning(f"the devices could not be kept: {err}")

    # ---- the devices ---------------------------------------------------------------------------------------------------

    def of(self, iris: str) -> Device:
        """The one that asks; a new one is met here."""
        with self.changed:
            found = self.all.get(iris)
            if found is None:
                found = self.all[iris] = Device(iris)
            self.all.move_to_end(iris)
            while len(self.all) > DEVICES_MOST:
                self.all.popitem(last=False)
            return found

    def find(self, iris: str = "") -> Device | None:
        """One the person or the AI names; "" is the last one that came."""
        with self.changed:
            return self.all.get(iris) if iris else next(reversed(self.all.values()), None)

    def tell(self) -> None:
        with self.changed:
            self.version += 1
            self.changed.notify_all()

    def stop(self) -> None:
        self.over = True
        for clock in list(self.leaving.values()):
            clock.cancel()
        self.tell()
        self.keep()

    def heard(self, device: Device, said: Mapping[str, Any] | None) -> None:
        """It asked something; `said` is what it tells of itself (0.4.0 on)."""
        was = (device.here, device.gist())
        device.heard, device.at = time.monotonic(), time.time()
        if said is None:
            return
        device.said = {key: said[key] for key in ("version", "battery", "power", "wifi", "lit", "free", "network")
                       if isinstance(said.get(key), (str, int, float, bool)) and len(str(said[key])) <= 64}
        if device.updating and device.said.get("version") == self.firmware.get("version"):
            device.updating = 0.0
        if was != (True, device.gist()):
            self.keep()
            self.told()

    def left(self, device: Device) -> None:
        """Its question was answered. If it does not ask again the page has to hear of it."""
        def gone() -> None:
            if not device.here and not self.over:
                self.told()

        with self.changed:
            before = self.leaving.pop(device.iris, None)
            clock = self.leaving[device.iris] = threading.Timer(HERE_S + 0.5, gone)
        if before:
            before.cancel()
        clock.daemon = True
        clock.start()

    # ---- orders --------------------------------------------------------------------------------------------------------

    def order(self, device: Device, does: str, **with_: Any) -> None:
        """To be taken by the device's next question, at most once."""
        lasts = UPDATE_S if does == "update" else ORDER_S
        with self.changed:
            if does == "look" and any(one["do"] == "look" for _, one in device.orders):
                return
            device.orders.append((time.monotonic() + lasts, {"do": does, **with_}))
        self.tell()

    def take(self, device: Device) -> list[dict[str, Any]]:
        with self.changed:
            now, found = time.monotonic(), []
            while device.orders:
                until, one = device.orders.popleft()
                if until >= now:
                    found.append(one)
            return found

    def set(self, device: Device, given: Mapping[str, Any]) -> None:
        device.settings = settings.settle({**device.settings, **given})
        self.keep()
        self.tell()
        self.told()

    def update(self, device: Device) -> bool:
        """The newest program, which this plugin's version names. False: it has it, or there is none."""
        if not self.newer(device):
            return False
        device.updating = time.monotonic() + UPDATE_S
        self.order(device, "update", path=self.firmware["path"], sha256=self.firmware["sha256"])
        self.told()
        return True

    def newer(self, device: Device) -> str:
        newest = self.firmware.get("version")
        return newest if newest and device.new and parts(newest) > parts(device.said.get("version")) else ""

    # ---- the glass -----------------------------------------------------------------------------------------------------

    def watch(self, device: Device) -> None:
        """The page is open: every change on the glass sends its picture."""
        device.watched = time.monotonic() + WATCHED_S
        if device.glass is None or device.glass_of != device.drawn:
            self.look(device)

    def look(self, device: Device) -> None:
        if device.new:
            self.order(device, "look")

    def drew(self, device: Device, seal: str) -> None:
        if seal == device.drawn:
            return
        device.drawn = seal
        if device.watched > time.monotonic():
            self.look(device)
        elif device.watched:
            device.watched = 0.0
            self.told()  # a page still open says so again

    def show(self, device: Device, view: dict[str, Any], seconds: float) -> None:
        """A view of the AI's, over whatever is on, until it is touched or its time ends."""
        with self.changed:
            device.touched, device.shown = None, (view, time.monotonic() + seconds)
        self.tell()

    def wait_for(self, until: Callable[[], Any], seconds: float) -> Any:
        """What `until` answers once it is something, or at the end of the time."""
        end = time.monotonic() + seconds
        with self.changed:
            while not (found := until()) and (left := end - time.monotonic()) > 0 and not self.over:
                self.changed.wait(left)
            return found

    def pictured(self, device: Device, picture: bytes | None, seal: str) -> None:
        with self.changed:
            if picture:
                device.glass, device.glass_of = picture, seal
            device.glass_turn += 1
            self.version += 1
            self.changed.notify_all()
        self.told()

    # ---- pictures of the faces -----------------------------------------------------------------------------------------

    def keep_picture(self, name: str, data: bytes) -> None:
        with self.changed:
            self.pictures[name] = data
            self.pictures.move_to_end(name)
            while sum(map(len, self.pictures.values())) > PICTURES_BYTES:
                self.pictures.popitem(last=False)
