"""features/asking over the real devices' link and a fake file: one thing asked of a device."""

from __future__ import annotations

import pytest

from backend.adapters.devices import Devices
from backend.features.asking.handler import Asking
from ech0_plugin import errors
from fakes import LOG, FakeDeviceFile, FakeScreens


def _asking(firmware=None):
    devices, screens = Devices(FakeDeviceFile(firmware), LOG, lambda: None), FakeScreens()
    one = devices.of("iris-1")
    one.said = {"version": "0.6.0"}
    return Asking(devices, screens.home), devices, one, screens


def test_home_goes_to_ecH0s_own_start_and_tells_the_device():
    asking, devices, one, screens = _asking()
    one.face = "clock"
    asking.ask(one, "home")
    assert one.face == "" and screens.homes == ["iris-1"] and [o["do"] for o in devices.take(one)] == ["home"]


def test_a_tap_is_an_order_and_asks_for_a_new_picture():
    asking, devices, one, _screens = _asking()
    asking.ask(one, "tap", x=10, y=20)
    assert [o for o in devices.take(one)] == [{"do": "tap", "x": 10, "y": 20}, {"do": "look"}]


def test_an_old_program_and_no_newer_one_are_refused():
    asking, _devices, one, _screens = _asking()
    with pytest.raises(errors.Refused):
        asking.ask(one, "update")
    one.said = {}
    with pytest.raises(errors.Refused):
        asking.ask(one, "tap")
