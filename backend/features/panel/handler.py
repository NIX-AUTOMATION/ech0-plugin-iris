"""`nix.iris@1`, ECH0's side: the page Iris sees the devices, how each behaves and its glass, and asks things of it."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from ech0_plugin import File, errors

from ...domain.device import Device
from ...domain.glass import SIDE
from ...domain.numbers import bounded
from ...domain.sounds import NAMED
from ...ports import Devices, FaceRow, Faces, Stage

MIDDLE = SIDE // 2


class Panel:
    def __init__(self, devices: Devices, faces: Faces, stage: Stage) -> None:
        self.devices, self.faces, self.stage = devices, faces, stage

    def _of(self, iris: str) -> Device:
        found = self.devices.find(iris)
        if found is None:
            raise errors.Invalid("no Iris has that name")
        return found

    def ask(self, device: Device, do: str, x: object = MIDDLE, y: object = MIDDLE, way: str = "left", sound: str = "ding") -> None:
        """One thing asked of the device, by the page or by the AI. What changes its pages sends a new picture too."""
        if not device.new:
            raise errors.Refused("this Iris has an old program")
        if do == "home":
            self.stage.home(device)
            self.devices.order(device, do)
            return
        if do == "update":
            if not self.devices.update(device):
                raise errors.Refused("it has the newest program")
            return
        more: dict[str, Any] = {}
        if do == "tap":
            more = {"x": round(bounded(x, 0, SIDE - 1, MIDDLE)), "y": round(bounded(y, 0, SIDE - 1, MIDDLE))}
        elif do == "slide":
            more = {"way": way}
        elif do == "sound":
            more = {"notes": NAMED[sound]}
        self.devices.order(device, do, **more)
        if do in ("tap", "slide", "lower", "upper", "lit"):
            self.devices.look(device)

    def _told(self, one: Device, faces: list[FaceRow]) -> dict[str, Any]:
        on = self.stage.where(one)
        return {"iris": one.iris, "name": one.name, "here": self.devices.here(one), "new": one.new, "version": one.said.get("version", ""),
                "newer": self.devices.newer(one), "updating": self.devices.updating(one), "battery": one.said.get("battery", -1),
                "power": one.said.get("power") is True, "bars": one.bars(), "network": one.said.get("network", ""),
                "lit": one.said.get("lit") is True,
                "at": datetime.fromtimestamp(one.at, timezone.utc).isoformat() if one.at else None,
                "settings": one.settings, "glass": one.glass_turn if one.glass else 0,
                "face": next((title for plugin, title, _ in faces if plugin == on), "")}

    def list(self, language: str = "es") -> dict[str, Any]:
        faces = self.faces.all(language)
        return {"devices": [self._told(one, faces) for one in self.devices.everyone()],
                "faces": [{"plugin": plugin, "title": title} for plugin, title, _ in faces], "sounds": [*NAMED]}

    def set(self, iris: str, name: str | None = None, **given: Any) -> dict[str, Any]:
        one = self._of(iris)
        if name is not None:
            self.devices.rename(one, name)
        wanted = {key: value for key, value in given.items() if value is not None}
        if wanted:
            self.devices.set(one, wanted)
        return one.settings

    def do(self, iris: str, do: str, x: int = MIDDLE, y: int = MIDDLE, way: str = "left", sound: str = "ding") -> dict[str, Any]:
        self.ask(self._of(iris), do, x, y, way, sound)
        return {}

    def forget(self, iris: str) -> dict[str, Any]:
        """One that is no longer the person's. If it comes in again it is met again."""
        self.devices.forget(self._of(iris))
        return {}

    def watch(self, iris: str) -> dict[str, Any]:
        self.devices.watch(self._of(iris))
        return {}

    def glass(self, iris: str, turn: str = "") -> Any:
        """`turn` only makes each picture's address another one: a browser keeps what it has already read."""
        picture = self._of(iris).glass
        if picture is None:
            raise errors.Invalid("no picture has come yet")
        return File("iris.png", "image/png", picture)

    def table(self) -> dict[str, Callable[..., Any]]:
        return {"devices.list": self.list, "device.set": self.set, "device.do": self.do, "device.forget": self.forget,
                "device.watch": self.watch, "glass.get": self.glass}
