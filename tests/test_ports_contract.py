"""The same cases against the fakes (tests/fakes.py) and the real adapters: the devices' file on disk and in memory,
and the faces as ECH0's runtime is asked for them."""

from __future__ import annotations

import pytest

from backend.adapters.ctx_faces import CtxDoor, CtxFaces
from backend.adapters.device_file import DeviceFile
from backend.ports import FACES, PLUGIN, VERSION
from fakes import FakeDeviceFile


@pytest.fixture(params=["fake", "real"])
def file(request, tmp_path):
    if request.param == "fake":
        return FakeDeviceFile({"version": "0.6.0"})
    firmware = tmp_path / "firmware.json"
    firmware.write_text('{"version": "0.6.0"}', encoding="utf-8")
    return DeviceFile(tmp_path / "data", firmware)


def test_nothing_kept_reads_empty_and_what_is_kept_reads_back(file):
    assert file.read() == {}
    rows = {"iris-1": {"name": "Cocina", "settings": {"light": 50}, "said": {"version": "0.6.0"}, "at": 1.5}}
    file.write(rows)
    assert file.read() == rows
    file.write({})
    assert file.read() == {}


def test_the_program_a_device_may_take(file):
    assert file.firmware() == {"version": "0.6.0"}


def test_a_missing_program_file_is_no_program(tmp_path):
    assert DeviceFile(tmp_path, tmp_path / "none.json").firmware() == {} == FakeDeviceFile().firmware()


class _Ctx:
    """ECH0's runtime as the adapter calls it, written down."""

    name = "iris"

    def __init__(self):
        self.calls = []

    def listed(self, *contract):
        self.calls.append(("listed", contract))
        return ["clock"]

    def providers(self, *contract):
        self.calls.append(("providers", contract))
        return ["clock"]

    def call_all(self, *args, **kw):
        self.calls.append(("call_all", args, kw))
        return []

    def call(self, *args, **kw):
        self.calls.append(("call", args, kw))
        return {}

    def caller(self):
        return "clock"

    def requester(self):
        return {"who": "owner"}


def test_the_faces_are_asked_by_the_contract_as_this_plugin():
    ctx = _Ctx()
    faces = CtxFaces(ctx)
    assert faces.me == "iris" and faces.listed() == ["clock"] and faces.providers() == ["clock"]
    faces.describe_all(timeout=3.0)
    faces.describe("clock", timeout=3.0)
    faces.get("clock", "en", timeout=8.0)
    faces.act("clock", {"do": "x", "value": "", "language": "es"}, timeout=20.0)
    assert ctx.calls[2:] == [
        ("call_all", (FACES, VERSION, "describe", {}), {"timeout": 3.0}),
        ("call", (FACES, VERSION, "describe", {}), {"plugin": "clock", "timeout": 3.0}),
        ("call", (FACES, VERSION, "get", {"language": "en"}), {"plugin": "clock", "timeout": 8.0}),
        ("call", (FACES, VERSION, "act", {"do": "x", "value": "", "language": "es"}),
         {"plugin": "clock", "requester": PLUGIN, "timeout": 20.0})]
    door = CtxDoor(ctx)
    assert door.caller() == "clock" and door.requester() == {"who": "owner"}
