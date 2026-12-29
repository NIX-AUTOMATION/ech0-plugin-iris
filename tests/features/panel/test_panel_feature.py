"""features/panel over fakes: the page sees the devices and asks one thing of them through features/asking."""

from __future__ import annotations

import pytest

from backend.adapters.devices import Devices
from backend.features.panel.handler import Panel
from ech0_plugin import errors
from fakes import LOG, FakeDeviceFile


class _Glass:
    def faces(self, language):
        return [("clock", "Reloj", "")]

    def where(self, device):
        return "clock"


def test_the_page_lists_names_and_asks():
    devices, asked = Devices(FakeDeviceFile(), LOG, lambda: None), []
    devices.of("iris-1").said = {"version": "0.6.0"}
    panel = Panel(devices, _Glass(), lambda device, do, *rest: asked.append((device.iris, do, *rest)))
    listed = panel.list("es")
    assert [d["iris"] for d in listed["devices"]] == ["iris-1"] and listed["devices"][0]["face"] == "Reloj"
    panel.set("iris-1", name="  Mi   Iris ")
    assert devices.find("iris-1").name == "Mi Iris"
    panel.do("iris-1", "tap", x=1, y=2)
    assert asked == [("iris-1", "tap", 1, 2, "left", "ding")]
    with pytest.raises(errors.Invalid):
        panel.do("nobody", "tap")
