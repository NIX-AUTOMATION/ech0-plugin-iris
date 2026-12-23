"""`nix.iris@1`, ECH0's side: the page «Iris» sees the devices, how each behaves and its glass, and asks things of it."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from ech0_plugin import File, errors

from ..domain.sounds import NAMED
from .devices import Device, Devices
from .window import Window

# What the device does by itself when asked.
DOES = ("lit", "dark", "restart", "tap", "slide", "lower", "upper", "shake", "sound", "look")
WAYS = ("left", "right", "up", "down")


def ask(devices: Devices, window: Window, device: Device, do: str, x: int = 233, y: int = 233, way: str = "left",
        sound: str = "ding") -> None:
    """One thing asked of the device. What changes its own pages sends a new picture too."""
    if not device.new:
        raise errors.Refused("this Iris has an old program")
    if do == "home":
        device.face, device.shown = "", None
        window.screens.home(device)
        devices.order(device, "home")
        devices.tell()
        return
    if do == "update":
        if not devices.update(device):
            raise errors.Refused("it has the newest program")
        return
    if do == "tap":
        devices.order(device, do, x=x, y=y)
    elif do == "slide":
        devices.order(device, do, way=way)
    elif do == "sound":
        devices.order(device, do, notes=NAMED[sound])
    else:
        devices.order(device, do)
    if do in ("tap", "slide", "lower", "upper", "lit"):
        devices.look(device)


class Panel:
    def __init__(self, devices: Devices, window: Window) -> None:
        self.devices, self.window = devices, window

    def _of(self, iris: str) -> Device:
        found = self.devices.find(iris)
        if found is None:
            raise errors.Invalid("no Iris has that name")
        return found

    def _told(self, one: Device, faces: list[tuple[str, str, str]]) -> dict[str, Any]:
        return {"iris": one.iris, "name": one.name, "here": one.here, "new": one.new, "version": one.said.get("version", ""),
                "newer": self.devices.newer(one), "updating": one.updating > 0, "battery": one.said.get("battery", -1),
                "power": one.said.get("power") is True, "bars": one.bars(), "network": one.said.get("network", ""),
                "lit": one.said.get("lit") is True,
                "at": datetime.fromtimestamp(one.at, timezone.utc).isoformat() if one.at else None,
                "settings": one.settings, "glass": one.glass_turn if one.glass else 0,
                "face": next((title for plugin, title, _ in faces if plugin == self.window.where(one)), "")}

    def list(self, language: str = "es") -> dict[str, Any]:
        faces = self.window.faces(language)
        return {"devices": [self._told(one, faces) for one in reversed(list(self.devices.all.values()))],
                "faces": [{"plugin": plugin, "title": title} for plugin, title, _ in faces], "sounds": list(NAMED)}

    def set(self, iris: str, name: str | None = None, **given: Any) -> dict[str, Any]:
        one = self._of(iris)
        if name is not None:
            one.name = " ".join(name.split())[:40]
        self.devices.set(one, {key: value for key, value in given.items() if value is not None})
        return one.settings

    def do(self, iris: str, do: str, x: int = 233, y: int = 233, way: str = "left", sound: str = "ding") -> dict[str, Any]:
        ask(self.devices, self.window, self._of(iris), do, x, y, way, sound)
        return {}

    def forget(self, iris: str) -> dict[str, Any]:
        """One that is no longer the person's. If it comes in again it is met again."""
        self._of(iris)
        with self.devices.changed:
            self.devices.all.pop(iris, None)
        self.devices.keep()
        self.devices.told()
        return {}

    def watch(self, iris: str) -> dict[str, Any]:
        self.devices.watch(self._of(iris))
        return {}

    def glass(self, iris: str, turn: str = "") -> Any:
        picture = self._of(iris).glass
        if picture is None:
            raise errors.Invalid("no picture has come yet")
        return File("iris.png", "image/png", picture)

    def table(self) -> dict[str, Callable[..., Any]]:
        return {"devices.list": self.list, "device.set": self.set, "device.do": self.do, "device.forget": self.forget,
                "device.watch": self.watch, "glass.get": self.glass}


