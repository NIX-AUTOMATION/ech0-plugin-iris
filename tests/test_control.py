"""The device controlled from ECH0: its settings, what it is asked to do, its glass, and what the AI puts on it."""

import base64
import json
import threading
import time

import pytest
from ech0_plugin import errors
from ech0_plugin.testing import Harness
from test_canvas import png
from test_iris_plugin import ME, PLUGIN, Counter, texts

SELF = {"version": "0.4.0", "battery": 80, "power": False, "wifi": -70, "lit": True, "free": 70, "network": "casa"}


class Device:
    """Asks as the real one does: says what it has, does what comes."""

    def __init__(self, h, **said):
        self.h, self.said, self.seen, self.kept, self.view, self.done = h, {**SELF, **said}, "", "", None, []

    def ask(self, wait=0):
        got = self.h.call("nix.iris", 1, "view.get", {**ME, "seen": self.seen, "kept": self.kept, "device": self.said, "wait": wait})
        return self.take(got)

    def act(self, do, turn, value=""):
        return self.take(self.h.call("nix.iris", 1, "view.act", {**ME, "do": do, "turn": turn, "value": value}))

    def take(self, got):
        self.seen, self.view = got["seen"], got.get("view", self.view)
        self.kept = got.get("device", {}).get("kept", self.kept)
        self.done += got.get("orders", [])
        return got


class Drawer(Counter):
    def get(self, language="es"):
        return {"canvas": [{"type": "text", "text": self.n}, {"type": "image", "png": base64.b64encode(png()).decode()}], "on": {"shake": "add"}}


SHIPPED = json.loads((PLUGIN / "backend/firmware.json").read_text(encoding="utf-8"))


@pytest.fixture
def iris(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        face = Drawer("Dibujo")
        h.add_peer("dibujo", {"nix.faces@1": face.table()})
        yield h, Device(h), face


def panel(h, operation, **arguments):
    return h.call("nix.iris", 1, operation, arguments)


def later(run):
    found = {}
    thread = threading.Thread(target=lambda: found.update(answer=run()))
    thread.start()
    time.sleep(0.3)
    return thread, found


def test_a_canvas_reaches_the_new_device_with_its_pictures_and_the_old_one_is_told(iris):
    h, device, face = iris
    device.ask()
    shown = device.act("@face:dibujo", "1")["view"]
    name = shown["canvas"][1]["image"]
    picture = h.call("nix.iris", 1, "image.get", {"iris": "iris-1", "name": name})
    assert picture.data == png() and shown["back"] == "@home" and shown["on"] == {"shake": "add"}
    with pytest.raises(errors.Invalid):
        h.call("nix.iris", 1, "image.get", {"iris": "iris-1", "name": "0" * 16})
    assert device.act("add", "2")["view"]["canvas"][0]["text"] == "1"
    old = h.call("nix.iris", 1, "view.act", {"iris": "old", "do": "@face:dibujo", "turn": "1"})
    assert texts(old) == ["Esta cara necesita el Iris nuevo"] and "orders" not in old and "device" not in old


def test_a_setting_changed_in_ech0_reaches_the_device_at_once_and_only_once(iris):
    h, device, _ = iris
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
    h, device, _ = iris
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


def test_an_order_is_not_lost_in_a_line_that_broke(iris):
    h, device, _ = iris
    device.ask()
    broken, lost = later(lambda: h.call("nix.iris", 1, "view.get", {**ME, "seen": device.seen, "kept": device.kept, "device": SELF, "wait": 10}))
    thread, _found = later(lambda: device.ask(10))
    broken.join(2)
    assert lost["answer"] == {"seen": device.seen}, "the newer question took its place"
    panel(h, "device.do", iris="iris-1", do="lit")
    thread.join(5)
    assert device.done[0] == {"do": "lit"}


def test_an_order_nobody_takes_is_dropped(iris, monkeypatch):
    h, device, _ = iris
    device.ask()
    now = time.monotonic()
    panel(h, "device.do", iris="iris-1", do="restart")
    monkeypatch.setattr("backend.features.devices.time.monotonic", lambda: now + 60, raising=False)
    modules = [m for name, m in __import__("sys").modules.items() if name.endswith("features.devices")]
    for module in modules:
        monkeypatch.setattr(module.time, "monotonic", lambda: now + 60)
    device.ask()
    assert device.done == []


def test_the_page_sees_the_glass(iris):
    h, device, _ = iris
    device.ask()
    told = panel(h, "devices.list")["devices"][0]
    assert told["here"] and told["new"] and told["battery"] == 80 and told["bars"] == 2 and told["glass"] == 0 and told["version"] == "0.4.0"
    assert {"plugin": "dibujo", "title": "Dibujo"} in panel(h, "devices.list")["faces"]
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
    device.act("@face:dibujo", "7")
    device.ask()
    assert device.done == [{"do": "look"}], "every change sends its picture while the page is open"
    with pytest.raises(errors.Invalid):
        h.call("nix.iris", 1, "glass.put", {"iris": "iris-1", "wide": 32, "data": "AAAA"})
    h.call("nix.iris", 1, "glass.put", {"iris": "iris-1"})


def test_the_name_and_the_settings_outlive_a_restart_and_can_be_forgotten(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        Device(h).ask()
        panel(h, "device.set", iris="iris-1", name="  La de  la cocina ", volume=10)
    with Harness(PLUGIN, home=tmp_path) as h:
        told = panel(h, "devices.list")["devices"][0]
        assert told["name"] == "La de la cocina" and told["settings"]["volume"] == 10 and not told["here"] and told["at"]
        panel(h, "device.forget", iris="iris-1")
        assert panel(h, "devices.list")["devices"] == []
    with Harness(PLUGIN, home=tmp_path) as h:
        assert panel(h, "devices.list")["devices"] == []


def test_iris_starts_on_the_face_the_person_chose_and_a_face_can_come_up_by_itself(iris):
    h, device, face = iris
    device.ask()
    panel(h, "device.set", iris="iris-1", home="dibujo")
    assert device.ask()["view"]["canvas"] and device.view["back"] == "@faces"
    assert "Dibujo" in texts(device.act("@faces", "1")) and device.view["back"] == "@home"
    assert device.act("@home", "2")["view"]["canvas"]
    panel(h, "device.set", iris="iris-1", home="")
    assert "pieces" in device.ask()["view"]
    h.deliver("FaceChanged", {"show": True}, sender="dibujo")
    assert "canvas" in device.ask(5)["view"]


def test_the_ai_puts_something_on_the_glass_and_hears_the_answer(iris):
    h, device, face = iris
    assert "No Iris" in h.call_tool("show", {"view": {"canvas": []}})["text"]
    device.ask()
    question = {"canvas": [{"type": "text", "text": "¿Café?"}, {"type": "box", "w": 200, "h": 80, "y": 350, "fill": "live", "do": "yes"}]}
    thread, found = later(lambda: h.call_tool("show", {"view": question, "wait": 10}))
    shown = device.ask()["view"]
    assert shown["canvas"][0]["text"] == "¿Café?" and shown["wake"] and shown["back"] == "@home" and "on" not in shown
    back = device.act("yes", "1", "200,350")
    thread.join(5)
    assert json.loads(found["answer"]["text"]) == {"shown": True, "problems": [], "touched": {"do": "yes", "value": "200,350"}}
    assert "pieces" in back["view"] and face.acts == [], "what was under it is there again, and no face heard of it"
    h.call_tool("show", {"view": {"canvas": [{"type": "text", "text": "Hola"}]}, "seconds": 0.3})
    assert device.ask()["view"]["on"] == {"tap": "@home"}
    assert "pieces" in device.ask(3)["view"], "it goes when its time ends"
    assert json.loads(h.call_tool("show", {"view": {"canvas": "x"}})["text"])["shown"] is False


def test_the_ai_sees_the_glass_and_controls_the_device(iris):
    h, device, _ = iris
    device.ask()
    thread, found = later(lambda: h.call_tool("look", {}))
    device.ask()
    assert device.done == [{"do": "look"}]
    h.call("nix.iris", 1, "glass.put", {"iris": "iris-1", "wide": 32, "seen": device.seen, "data": base64.b64encode(bytes((255, 0, 0xF8)) * 4).decode()})
    thread.join(5)
    assert found["answer"]["content"][0]["mimeType"] == "image/png"
    device.done = []
    told = json.loads(h.call_tool("control", {"light": 20, "do": "sound", "sound": "ding"})["text"])
    assert told["settings"]["light"] == 20 and told["listening"] and told["device"]["battery"] == 80
    device.ask()
    assert [o["do"] for o in device.done] == ["sound"]
    assert "No plugin gives" in h.call_tool("control", {"home": "nadie"})["text"]


def test_an_old_program_is_not_asked_what_it_cannot_do(iris):
    h, _, _ = iris
    h.call("nix.iris", 1, "view.get", ME)
    assert "old program" in h.call_tool("look", {})["text"]
    with pytest.raises(errors.Refused):
        panel(h, "device.do", iris="iris-1", do="tap")
    assert panel(h, "devices.list")["devices"][0]["new"] is False


def test_the_program_this_version_names_is_one_a_device_would_take():
    assert SHIPPED["path"] == f"/iris/iris-{SHIPPED['version']}.bin" and SHIPPED["bytes"] > 1_000_000
    assert len(SHIPPED["sha256"]) == 64 and set(SHIPPED["sha256"]) <= set("0123456789abcdef")


def test_a_newer_program_is_offered_and_asked_for_once(iris):
    h, device, _ = iris
    devices = next(m for name, m in __import__("sys").modules.items() if name.endswith("features.devices"))
    found = [o for o in __import__("gc").get_objects() if type(o) is devices.Devices and not o.over]
    for one in found:
        one.firmware = {"version": "0.4.10", "path": "/iris/iris-0.4.10.bin", "sha256": "a" * 64, "bytes": 1}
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
