"""One thing asked of a device: from the page «Iris» (`device.do`) and from the AI (`iris__control`'s `do`). What
changes its own pages sends a new picture too."""

from __future__ import annotations

from collections.abc import Callable

from ech0_plugin import errors

from ...domain.device import LOOK_AFTER
from ...domain.sounds import NAMED
from ...ports import Device, Devices


class Asking:
    def __init__(self, devices: Devices, home: Callable[[Device], None]) -> None:
        """`home`: ECH0's own screens on this device go back to their start (features/screens, from setup)."""
        self.devices, self.home = devices, home

    def ask(self, device: Device, do: str, x: int = 233, y: int = 233, way: str = "left", sound: str = "ding") -> None:
        devices = self.devices
        if not device.new:
            raise errors.Refused("this Iris has an old program")
        if do == "home":
            device.face, device.shown = "", None
            self.home(device)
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
        if do in LOOK_AFTER:
            devices.look(device)
