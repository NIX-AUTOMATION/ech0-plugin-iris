"""features/making over fakes: the AI's tools, as setup adds them."""

from __future__ import annotations

from backend.adapters.devices import Devices
from backend.features.making import handler as making
from fakes import LOG, FakeDeviceFile, FakeFaces


class _Window:
    def ask(self, face, language):
        return {"pieces": []}, None, []


def _tools(faces=None):
    devices = Devices(FakeDeviceFile(), LOG, lambda: None)
    found = {name: (handler, read_only) for name, _d, _s, handler, read_only in
             making.tools(faces or FakeFaces({"clock": {}}), _Window(), devices, lambda *a: None)}
    return found, devices


def test_the_tools_and_which_only_read():
    found, _devices = _tools()
    assert {name: read_only for name, (_h, read_only) in found.items()} == {
        "guide": True, "check": True, "look": True, "show": False, "control": False}
    assert "Iris" in found["guide"][0]({})


def test_check_names_only_running_faces_but_its_own():
    found, _devices = _tools(FakeFaces({"iris": {}, "clock": {}, "off": {}}, down={"off"}))
    assert found["check"][0]({"face": "off"}).endswith("These do: clock.")


def test_control_without_a_device():
    found, _devices = _tools()
    assert found["control"][0]({}) == "No Iris has come into this ECH0 yet."
