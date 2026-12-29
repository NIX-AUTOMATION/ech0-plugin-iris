"""ECH0 itself on Iris: the panel's home, V0, artifacts, Marketplace, notices, computers and settings, each a page made
from what the other plugins answer (adapters/reach.py, handed in by setup). One module per part has its pages (`SCREENS`), what a touch does
(`ACTS`), and which of those touches change something outside Iris (`SURE`).

`go:<page>[:<which>]` goes to a page and `@back` comes back to where the finger was. A touch of `SURE` counts only from
a real finger: the device sends it by `view.sure`, never one the AI asked for. On the glass its `do` starts with `@`,
which nothing but Iris's own pages may name (domain/view.py): a face, or what the AI shows, cannot put it under a finger."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

from ech0_plugin import errors

from ...ports import Device, Devices, Reach
from . import activity, artifacts, chat, computers, home, memory, more, notices, settings, store
from .scene import Quiet, Scene, State

PARTS = (home, chat, artifacts, store, notices, computers, settings, memory, activity, more)
PAGES: dict[str, Callable[[Scene], dict]] = {name: draw for part in PARTS for name, draw in part.SCREENS.items()}
ACTS: dict[str, Callable[[Scene, str, str], None]] = {name: act for part in PARTS for name, act in part.ACTS.items()}
ACTS["wish"] = lambda s, _which, value: chat.send(s, "", s.say(f"Quiero un plugin: {value}", f"I want a plugin: {value}") if value.strip() else "")
SURE = frozenset({"wish"}).union(*(part.SURE for part in PARTS))
OWN = frozenset({"go:account", "go:reports"})  # what only the person reads: these open with their finger too
# After these, what the pages show may be another thing.
EVENTS = ("SoulChanged", "ArtifactDeleted", "PluginsChanged", "PackageChanged", "PluginUpdatedByItself", "DevicesChanged", "OwnerSignedIn",
          "OwnerSignedOut", "ToolsChanged")


class Screens:
    def __init__(self, reach: Reach, devices: Devices, now: Callable[[], datetime],
                 faces: Callable[[str], list[tuple[str, str, str]]], log: Any) -> None:
        self.reach, self.devices, self.now, self.faces, self.log = reach, devices, now, faces, log

    def told(self, _payload: Any = None) -> None:
        self.reach.forget()
        self.devices.tell()

    @staticmethod
    def of(device: Device) -> State:
        if device.state is None:
            device.state = State()
        return device.state

    def home(self, device: Device) -> None:
        self.of(device).been = State().been

    def _scene(self, device: Device, language: str, **more_: Any) -> Scene:
        return Scene(self.reach, self.devices, device, self.of(device), language, now=self.now(), faces=lambda: self.faces(language), **more_)

    def draw(self, device: Device, language: str, requester: Any = None) -> dict[str, Any]:
        s = self._scene(device, language, requester=requester)
        ding = self._noticed(s)
        try:
            view = PAGES[s.place.name](s)
        except (Quiet, errors.CallError):
            view = s.plain(s.place.name if s.place.name in ("Orbit",) else s.say("Atrás", "Back"), "ui", s.say("No contesta ahora", "No answer now"),
                           s.say("Esta parte de tu ECH0 no contesta, o ya no está.", "This part of your ECH0 does not answer, or is not here any more."), refresh=6)
        for thing in view["canvas"]:
            if str(thing.get("do", "")).partition(":")[0] in SURE or thing.get("do") in OWN:
                thing.update(sure=True, do="@" + thing["do"])
        view["place"] = f"{s.place.visit % 1_000_000}:{s.place.name}{'+' + s.arg[-3:] if s.place.name in PAGED else ''}"[:23]
        if ding:
            view.update(sound="ding", wake=True)
        if s.told:
            view["refresh"] = min(view.get("refresh") or 60, max(s.state.told_until - time.monotonic(), 0) + 0.05)
        return view

    def called(self, device: Device) -> bool:
        """A notice has come since the last page was drawn: a small question for while nothing else happens."""
        if not self.reach.there("nix.notify"):
            return False
        latest = (self.reach.read("nix.notify", "status", fresh=1.0) or {}).get("latest")
        return isinstance(latest, int) and latest != self.of(device).notes.get("latest", latest)

    def _noticed(self, s: Scene) -> bool:
        """A notice that came just now shows at the foot of whatever is on, with its sound."""
        if not s.reach.there("nix.notify"):
            return False
        now = s.read("nix.notify", "status") or {}
        latest, before = now.get("latest"), s.note("latest")
        if not isinstance(latest, int) or latest == before:
            return bool(s.told and s.note("ding"))
        s.state.notes.update(latest=latest, ding=False)
        if before is None or latest < before or now.get("dnd"):
            return False
        newest = next(iter((s.read("nix.notify", "list", {"limit": 1}, fresh=0) or {}).get("items") or []), None)
        if not newest or newest.get("read") or newest.get("banner") is False or (s.place.name == "chat" and newest.get("source") == "agent"):
            return False
        if s.place.name != "notices":
            s.tell(str(newest.get("title") or ""))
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
            page, _, arg = which.partition(":")
            if page not in PAGES or (f"go:{page}" in OWN and not sure):
                return
            if page == s.place.name and page in PAGED and (arg or "0").isdigit():
                s.place.arg = arg  # another page of the same list
                return
            if page == "notice":
                try:
                    notices.opened(s, arg)
                except errors.CallError as err:
                    self.log.info(f"a notice was not marked as read: {type(err).__name__}")
            s.go(page, arg)
        elif name in ACTS and (sure or name not in SURE):
            try:
                ACTS[name](s, which, value)
            except (Quiet, errors.CallError) as err:
                s.failed(name, err)


PAGED = frozenset({"faces", "artifacts", "store", "found", "plugins", "notices", "computers", "tell", "memory", "activity", "chat", "models",
                   "topics", "permits", "mcp", "tools", "maker", "publishing", "reports", "guides"})
