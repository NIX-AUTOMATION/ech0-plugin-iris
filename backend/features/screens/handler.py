"""ECH0 itself on Iris: the panel's home, the person's AI, artifacts, Marketplace, notices, computers and settings, each a
page made from what the other plugins answer. One module per part has its pages (`SCREENS`), what a touch does (`ACTS`),
and which of those touches change something outside Iris (`SURE`); scene.py is what each one has in its hands.

`go:<page>[:<which>]` goes to a page and `@back` comes back to where the finger was. A touch of `SURE` counts only from
a real finger: the device sends it by `view.sure`, never one the AI asked for. On the glass its `do` starts with `@`,
which nothing but Iris's own pages may name (domain/cleaner.py): a face, or what the AI shows, cannot put it under a
finger."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

from ech0_plugin import errors

from ...domain.device import Device
from ...domain.numbers import counted
from ...ports import Devices, Ech0, FaceRow, Log
from . import access, activity, artifacts, chat, computers, home, made, mcp, memory, notices, settings, store, support, waits
from .scene import UNREADABLE, Place, Quiet, Scene, State, fields, rows_in

PARTS = (home, chat, artifacts, store, notices, computers, settings, memory, activity, access, mcp, made, support, waits)
PAGES: dict[str, Callable[[Scene], dict]] = {name: draw for part in PARTS for name, draw in part.SCREENS.items()}
ACTS: dict[str, Callable[[Scene, str, str], None]] = {name: act for part in PARTS for name, act in part.ACTS.items()}
SURE = frozenset().union(*(part.SURE for part in PARTS))
OWN = frozenset({"go:account", "go:reports"})  # what only the person reads: these open with their finger alone
CARRIED = OWN | {"go:notice"}                  # and coming to a notice marks it as read, which only theirs does
LISTS = frozenset({"faces", "artifacts", "store", "found", "plugins", "notices", "computers", "tell", "memory", "activity", "chat", "models",
                   "topics", "permits", "mcp", "tools", "maker", "publishing", "reports", "guides"})  # with more than one sheet
# After these, what the pages show may be another thing.
EVENTS = ("SoulChanged", "ArtifactDeleted", "PluginsChanged", "PackageChanged", "PluginUpdatedByItself", "DevicesChanged", "OwnerSignedIn",
          "OwnerSignedOut", "ToolsChanged")
TOLD_AT_MOST = 60  # seconds a page with a word at its foot waits to be drawn again


class Screens:
    def __init__(self, ech0: Ech0, devices: Devices, log: Log, now: Callable[[], datetime], faces: Callable[[str], list[FaceRow]]) -> None:
        self.ech0, self.devices, self.log, self.now, self.faces = ech0, devices, log, now, faces

    def told(self, _payload: Any = None) -> None:
        self.ech0.forget()
        self.devices.tell()

    @staticmethod
    def of(device: Device) -> State:
        if device.pages is None:
            device.pages = State()
        return device.pages

    def home(self, device: Device) -> None:
        self.of(device).been = [Place("home")]

    def _scene(self, device: Device, language: str, **more: Any) -> Scene:
        return Scene(self.ech0, self.devices, self.log, device, self.of(device), language, now=self.now(),
                     faces=lambda: self.faces(language), **more)

    def draw(self, device: Device, language: str, requester: Any = None) -> dict[str, Any]:
        s = self._scene(device, language, requester=requester)
        place, ding = s.place, self._noticed(s)
        try:
            view = PAGES[place.name](s)
        except UNREADABLE as err:
            tell = self.log.debug if isinstance(err, (Quiet, errors.CallError)) else self.log.warning
            tell(f"the page {place.name} of Iris could not be drawn: {type(err).__name__}: {err}")
            view = s.plain(s.say("Atrás", "Back"), "ui", s.say("No contesta ahora", "No answer now"),
                           s.say("Esta parte de tu ECH0 no contesta, o ya no está.", "This part of your ECH0 does not answer, or is not here any more."), refresh=6)
        for thing in view["canvas"]:
            does = str(thing.get("do", "")).split(":")
            if does[0] in SURE or ":".join(does[:2]) in CARRIED:  # after the page's name, its sheet
                thing.update(sure=True, do="@" + thing["do"])
        view["place"] = f"{place.visit % 1_000_000}:{place.name}{f'+{counted(place.arg)}' if place.name in LISTS else ''}"[:23]
        if ding:
            view.update(sound="ding", wake=True)
        if s.told:
            view["refresh"] = min(view.get("refresh") or TOLD_AT_MOST, max(s.state.told_until - time.monotonic(), 0) + 0.05)
        return view

    def called(self, device: Device) -> bool:
        """A notice has come since the last page was drawn: a small question for while nothing else happens."""
        if not self.ech0.there("nix.notify"):
            return False
        latest = fields(self.ech0.read("nix.notify", "status", fresh=1.0)).get("latest")
        return isinstance(latest, int) and latest != self.of(device).notes.get("latest", latest)

    def _noticed(self, s: Scene) -> bool:
        """A notice that came just now shows at the foot of whatever is on, with its sound."""
        if not s.ech0.there("nix.notify"):
            return False
        now = fields(s.read("nix.notify", "status"))
        latest, before = now.get("latest"), s.note("latest")
        if not isinstance(latest, int) or latest == before:
            return bool(s.told and s.note("ding"))
        s.state.notes.update(latest=latest, ding=False)
        if before is None or latest < before or now.get("dnd"):
            return False
        newest = fields(next(iter(rows_in(s.read("nix.notify", "list", {"limit": 1}, fresh=0), "items")), None))
        if not newest or newest.get("read") or newest.get("banner") is False or (s.place.name == "chat" and newest.get("source") == "agent"):
            return False
        if s.place.name != "notices":
            s.tell(notices.worded(s, newest, "title"))
        s.state.notes["ding"] = True
        return True

    def act(self, device: Device, do: str, value: str, language: str, requester: Any, sure: bool) -> None:
        sure, back = sure and do.startswith("@"), do == "@back"
        name, _, which = do.removeprefix("@").partition(":")
        s = self._scene(device, language, requester=requester, sure=sure)
        s.state.notes["ding"] = False
        if back:
            s.back()
        elif name == "go":
            self._go(s, which, sure)
        elif name in ACTS and (sure or name not in SURE):
            try:
                ACTS[name](s, which, value)
            except UNREADABLE as err:
                s.failed(name, err)

    def _go(self, s: Scene, where: str, sure: bool) -> None:
        page, _, arg = where.partition(":")
        if page not in PAGES or (f"go:{page}" in OWN and not sure):
            return
        if page in LISTS and page == s.place.name:
            s.place.arg = arg  # another sheet of the same list
            return
        if page == "notice":
            try:
                notices.opened(s, arg)
            except errors.CallError as err:
                self.log.info(f"a notice was not marked as read: {type(err).__name__}")
        s.go(page, arg)
