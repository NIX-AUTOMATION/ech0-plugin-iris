"""The device controlled from the page Iris of ECH0: its settings, what it is asked to do, its picture and its program."""

import base64
import json
import threading
import time

import pytest
from ech0_plugin import errors
from given import ME, PLUGIN, Counter, Device, later, part, running, started

SHIPPED = json.loads((PLUGIN / "backend/adapters/firmware.json").read_text(encoding="utf-8"))


@pytest.fixture
def iris(tmp_path):
    with started(tmp_path) as h:
        h.add_peer("drawing", {"nix.faces@1": Counter("Dibujo").table()})
        yield h, Device(h)


def panel(h, operation, **arguments):
    return h.call("nix.iris", 1, operation, arguments)


def test_a_setting_changed_in_ech0_reaches_the_device_at_once_and_only_once(iris):
    h, device = iris
    first = device.ask()
    assert first["device"]["light"] == 80 and "device" not in device.ask()
    thread, found = later(lambda: device.ask(10))
    start = time.monotonic()
    assert panel(h, "device.set", iris="iris-1", light=30, language="en", reach=True)["light"] == 30
    thread.join(5)
    got = found["answer"]
    assert time.monotonic() - start < 2 and got["device"] == {"kept": device.kept, "light": 30, "dark_after": 60, "volume": 60, "reach": True, "language": "en"}
    assert "device" not in device.ask() and "view" not in got
    with pytest.raises(errors.Invalid):
        panel(h, "device.set", iris="iris-1", light=500)
    with pytest.raises(errors.Invalid):
        panel(h, "device.set", iris="nobody", light=50)


def test_what_is_asked_of_the_device_is_taken_once(iris):
    h, device = iris
    device.ask()
    thread, found = later(lambda: device.ask(10))
    panel(h, "device.do", iris="iris-1", do="tap", x=10, y=400)
    thread.join(5)
    device.ask()
    assert device.done == [{"do": "tap", "x": 10, "y": 400}, {"do": "look"}]
    for order, sent in (({"do": "slide", "way": "up"}, {"do": "slide", "way": "up"}), ({"do": "restart"}, {"do": "restart"}),
                        ({"do": "sound", "sound": "done"}, {"do": "sound", "notes": [[784, 110], [988, 110], [1319, 260]]})):
        device.done = []
        panel(h, "device.do", iris="iris-1", **order)
        device.ask()
        assert device.done[0] == sent
    with pytest.raises(errors.Invalid):
        panel(h, "device.do", iris="iris-1", do="explode")
    device.said["version"] = SHIPPED["version"]
    device.ask()
    with pytest.raises(errors.Refused):  # it has the newest program
        panel(h, "device.do", iris="iris-1", do="update")


def test_an_order_nobody_takes_is_dropped(iris, monkeypatch):
    h, device = iris
    device.ask()
    now = time.monotonic()
    panel(h, "device.do", iris="iris-1", do="restart")
    monkeypatch.setattr(part("adapters.devices").time, "monotonic", lambda: now + 60)
    device.ask()
    assert device.done == []


def test_the_page_sees_the_glass(iris):
    h, device = iris
    device.ask()
    told = panel(h, "devices.list")["devices"][0]
    assert told["here"] and told["new"] and told["battery"] == 80 and told["bars"] == 2 and told["glass"] == 0 and told["version"] == "0.4.0"
    assert {"plugin": "drawing", "title": "Dibujo"} in panel(h, "devices.list")["faces"]
    panel(h, "device.watch", iris="iris-1")
    device.ask()
    assert device.done == [{"do": "look"}]
    glass = base64.b64encode((bytes((255, 0, 0xF8)) * 4)).decode()
    h.call("nix.iris", 1, "glass.put", {"iris": "iris-1", "wide": 32, "seen": device.seen, "data": glass})
    told = panel(h, "devices.list")["devices"][0]
    assert told["glass"] == 1 and panel(h, "glass.get", iris="iris-1", turn="1").data.startswith(b"\x89PNG")
    device.done = []
    panel(h, "device.watch", iris="iris-1")
    device.ask()
    assert device.done == [], "it has the picture of what is on"
    device.act("@face:drawing", "7")
    device.ask()
    assert device.done == [{"do": "look"}], "every change sends its picture while the page is open"
    with pytest.raises(errors.Invalid):
        h.call("nix.iris", 1, "glass.put", {"iris": "iris-1", "wide": 32, "data": "AAAA"})
    h.call("nix.iris", 1, "glass.put", {"iris": "iris-1"})


def test_the_name_and_the_settings_outlive_a_restart_and_can_be_forgotten(tmp_path):
    with started(tmp_path) as h:
        Device(h).ask()
        panel(h, "device.set", iris="iris-1", name="  La de  la cocina ", volume=10)
    with started(tmp_path) as h:
        told = panel(h, "devices.list")["devices"][0]
        assert told["name"] == "La de la cocina" and told["settings"]["volume"] == 10 and not told["here"] and told["at"]
        panel(h, "device.forget", iris="iris-1")
        assert panel(h, "devices.list")["devices"] == []
    with started(tmp_path) as h:
        assert panel(h, "devices.list")["devices"] == []


def test_the_program_this_version_names_is_one_a_device_would_take():
    assert SHIPPED["path"] == f"/iris/iris-{SHIPPED['version']}.bin" and SHIPPED["bytes"] > 1_000_000
    assert len(SHIPPED["sha256"]) == 64 and set(SHIPPED["sha256"]) <= set("0123456789abcdef")


def test_a_newer_program_is_offered_and_asked_for_once(iris):
    h, device = iris
    running(h, "Devices").firmware = {"version": "0.4.10", "path": "/iris/iris-0.4.10.bin", "sha256": "a" * 64, "bytes": 1}
    device.ask()
    assert panel(h, "devices.list")["devices"][0]["newer"] == "0.4.10"
    panel(h, "device.do", iris="iris-1", do="update")
    assert panel(h, "devices.list")["devices"][0]["updating"] is True
    device.ask()
    assert device.done == [{"do": "update", "path": "/iris/iris-0.4.10.bin", "sha256": "a" * 64}]
    device.said["version"] = "0.4.10"
    device.ask()
    told = panel(h, "devices.list")["devices"][0]
    assert told["newer"] == "" and told["updating"] is False


def test_an_old_program_is_not_asked_what_it_cannot_do(iris):
    h, _ = iris
    h.call("nix.iris", 1, "view.get", ME)
    with pytest.raises(errors.Refused):
        panel(h, "device.do", iris="iris-1", do="tap")
    assert panel(h, "devices.list")["devices"][0]["new"] is False


def test_a_name_alone_changes_no_setting_and_a_finger_stays_on_the_glass(iris):
    h, device = iris
    device.ask()
    before = panel(h, "devices.list")["devices"][0]["settings"]
    assert panel(h, "device.set", iris="iris-1", name="Sala") == before
    running(h, "Panel").ask(running(h, "Devices").find("iris-1"), "tap", 9999, float("nan"))
    device.ask()
    assert device.done[0] == {"do": "tap", "x": 465, "y": 233}


def test_the_page_can_look_while_devices_come_in(iris):
    h, _ = iris
    wrong = []

    def come(i):
        for n in range(15):
            try:
                h.call("nix.iris", 1, "view.get", {"iris": f"i{i}-{n}", "device": Device.SELF})
                panel(h, "devices.list")
            except Exception as err:  # noqa: BLE001 - in a thread: whatever fails is told to the test, which asserts it
                wrong.append(err)

    threads = [threading.Thread(target=come, args=(i,)) for i in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert wrong == [] and len(panel(h, "devices.list")["devices"]) == 16
