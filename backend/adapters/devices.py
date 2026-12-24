"""Every Iris that came in, kept in memory; what has to outlive a restart (its name, its settings) is one small file in
the plugin's data folder. Every question that waits, every tool and the panel's page use it at once: one lock."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from ech0_plugin.platform.files import read_json, write_json

from ..domain.device import HERE_S, Device, named, parts, said
from ..domain.settings import settle

DEVICES_MOST = 16
WATCHED_S = 600.0      # somebody has the page of the device open
ORDER_S = 20.0         # an order nobody took in this time is dropped: a restart an hour later helps nobody
UPDATE_S = 600.0
PICTURES_BYTES = 8_000_000


class Devices:
    """`told` is called when the page of ECH0 has to look again; `firmware` is the program this plugin names."""

    def __init__(self, file: Path, firmware: Mapping[str, Any], log: Any, told: Callable[[], None]) -> None:
        self.file, self.firmware, self.log, self.told = file, firmware, log, told
        self.changed = threading.Condition()   # every question that waits
        self.writing = threading.Lock()
        self.version = 0
        self.over = False
        self.leaving: dict[str, threading.Timer] = {}
        kept = read_json(file, {})
        self.all: OrderedDict[str, Device] = OrderedDict(
            (iris, Device(iris, one)) for iris, one in (kept.items() if isinstance(kept, dict) else ()) if isinstance(one, dict))
        self.pictures: OrderedDict[str, bytes] = OrderedDict()

    def _keep(self) -> None:
        with self.writing:  # the last one that writes has the last word
            with self.changed:
                kept = {one.iris: one.kept() for one in self.all.values()}
            try:
                write_json(self.file, kept)
            except OSError as err:
                self.log.warning(f"the devices could not be kept: {err}")

    # ---- the devices ---------------------------------------------------------------------------------------------------

    def of(self, iris: str) -> Device:
        """The one that asks; a new one is met here."""
        with self.changed:
            found = self.all.get(iris)
            if found is None:
                while len(self.all) >= DEVICES_MOST:
                    self._drop(self._least())
                found = self.all[iris] = Device(iris)
            self.all.move_to_end(iris)
            return found

    def _least(self) -> str:
        """The one to let go: the oldest that is away, one without a name first."""
        now = time.monotonic()
        return min(self.all.values(), key=lambda one: (one.here(now), bool(one.name))).iris

    def _drop(self, iris: str) -> None:
        self.all.pop(iris, None)
        clock = self.leaving.pop(iris, None)
        if clock:
            clock.cancel()

    def find(self, iris: str = "") -> Device | None:
        """One the person or the AI names; "" is the last one that came."""
        with self.changed:
            return self.all.get(iris) if iris else next(reversed(self.all.values()), None)

    def everyone(self) -> list[Device]:
        """The last one that came first."""
        with self.changed:
            return list(reversed(self.all.values()))

    def here(self, device: Device) -> bool:
        """It listens now."""
        return device.here(time.monotonic())

    def updating(self, device: Device) -> bool:
        return device.updating > time.monotonic()

    def forget(self, device: Device) -> None:
        with self.changed:
            self._drop(device.iris)
        self._keep()
        self.told()

    def rename(self, device: Device, name: str) -> None:
        device.name = named(name)
        self._keep()
        self.told()

    def set(self, device: Device, given: Mapping[str, Any]) -> None:
        with self.changed:
            device.settings = settle({**device.settings, **given})
        self._keep()
        self.tell()
        self.told()

    def stop(self) -> None:
        with self.changed:
            self.over = True
            clocks = list(self.leaving.values())
        for clock in clocks:
            clock.cancel()
        self.tell()
        self._keep()

    # ---- its questions -------------------------------------------------------------------------------------------------

    def heard(self, device: Device, told: Mapping[str, Any] | None) -> None:
        """It asked something; `told` is what it says of itself, None when it says nothing."""
        now = time.monotonic()
        with self.changed:
            was = (device.here(now), device.gist(), device.updating > 0)
            device.heard, device.at = now, time.time()
            if told is None:
                return
            device.said = said(told)
            if device.updating and (device.said.get("version") == self.firmware.get("version") or device.updating <= now):
                device.updating = 0.0  # it came back with it, or it did not manage
            same = was == (True, device.gist(), device.updating > 0)
        if not same:
            self._keep()
            self.told()

    def asks(self, device: Device) -> int:
        """A question that waits begins; an older one of the same device ends."""
        with self.changed:
            device.asking += 1
            device.question += 1
            self.changed.notify_all()
            return device.question

    def answered(self, device: Device, question: int) -> None:
        """If it does not ask again the page has to hear of it."""
        def gone() -> None:
            if not self.here(device) and not self.over:
                self.told()

        with self.changed:
            device.asking -= 1
            if question != device.question:
                return
            device.heard = time.monotonic()
            before = self.leaving.pop(device.iris, None)
            if before:
                before.cancel()
            if self.over or self.all.get(device.iris) is not device:
                return
            clock = self.leaving[device.iris] = threading.Timer(HERE_S + 0.5, gone)
            clock.daemon = True
            clock.start()

    def first_time(self, device: Device, turn: str) -> bool:
        """The same touch twice (its answer was lost) counts once."""
        with self.changed:
            if turn and turn == device.turn:
                return False
            device.turn = turn
            return True

    def tell(self) -> None:
        with self.changed:
            self.version += 1
            self.changed.notify_all()

    def moved(self, device: Device, question: int, version: int, seconds: float) -> bool:
        """Something changed since `version`, or this question is no longer the newest: waits for it up to `seconds`."""
        with self.changed:
            return self.changed.wait_for(lambda: self.version != version or self.over or device.question != question, seconds)

    def wait_for(self, until: Callable[[], Any], seconds: float) -> Any:
        """What `until` answers once it is something, or at the end of the time."""
        with self.changed:
            self.changed.wait_for(lambda: until() or self.over, seconds)
            return until()

    # ---- what it is asked to do ----------------------------------------------------------------------------------------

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
            now, orders = time.monotonic(), list(device.orders)
            device.orders.clear()
        return [one for until, one in orders if until >= now]

    def newer(self, device: Device) -> str:
        """The version it could have; "" when it has it, or there is none."""
        newest = self.firmware.get("version")
        return newest if newest and device.new and parts(newest) > parts(device.said.get("version")) else ""

    def update(self, device: Device) -> bool:
        """The newest program, which this plugin's version names. False: there is none for it."""
        if not self.newer(device):
            return False
        device.updating = time.monotonic() + UPDATE_S
        self.order(device, "update", path=self.firmware["path"], sha256=self.firmware["sha256"])
        self.told()
        return True

    # ---- its glass -----------------------------------------------------------------------------------------------------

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

    def showing(self, device: Device) -> tuple[dict[str, Any], float] | None:
        """The view the AI has on it now, and the seconds it has left."""
        with self.changed:
            left = device.shown[1] - time.monotonic() if device.shown else 0
            if left <= 0:
                device.shown = None
            return (device.shown[0], left) if device.shown else None

    def touched(self, device: Device, do: str, value: str) -> bool:
        """A touch on the AI's view: it is the AI's to hear, and what was under it is there again. False: there is none."""
        with self.changed:
            if not device.shown:
                return False
            device.touched, device.shown = {"do": do, "value": value}, None
            return True

    def pictured(self, device: Device, picture: bytes | None, seal: str) -> None:
        """Its glass, as it is; None: it has nothing it may show now."""
        with self.changed:
            if picture:
                device.glass, device.glass_of = picture, seal
            device.glass_turn += 1
        self.tell()
        self.told()

    def keep_picture(self, name: str, data: bytes) -> None:
        """One of a view, for the device to ask for."""
        with self.changed:
            self.pictures[name] = data
            self.pictures.move_to_end(name)
            while sum(map(len, self.pictures.values())) > PICTURES_BYTES:
                self.pictures.popitem(last=False)

    def picture(self, name: str) -> bytes | None:
        with self.changed:
            return self.pictures.get(name)
