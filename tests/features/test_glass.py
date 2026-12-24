"""What the device talks to: the view it gets, a touch, a face, its pictures, and a question that waits."""

import base64
import re
import time

import pytest
from ech0_plugin import errors
from given import ME, Counter, Device, later, png, started, texts


@pytest.fixture
def iris(tmp_path):
    with started(tmp_path) as h:
        counter = Counter()
        h.add_peer("counter", {"nix.faces@1": counter.table()})
        yield h, counter


@pytest.fixture
def drawn(tmp_path):
    """The same with a face that draws, and a device with a program that knows how to."""
    class Drawer(Counter):
        def get(self, language="es"):
            return {"canvas": [{"type": "text", "text": self.n}, {"type": "image", "png": base64.b64encode(png()).decode()}], "on": {"shake": "add"}}

    with started(tmp_path) as h:
        face = Drawer("Dibujo")
        h.add_peer("drawing", {"nix.faces@1": face.table()})
        yield h, Device(h), face


def ask(h, operation, **arguments):
    return h.call("nix.iris", 1, operation, {**ME, **arguments})


def test_the_home_has_the_time_and_every_face_by_its_title(iris):
    h, _ = iris
    home = ask(h, "view.get")
    assert re.fullmatch(r"\d\d:\d\d", texts(home)[0]) and texts(home)[2:] == ["Contador", "Ajustes"]
    assert [p.get("do") for p in home["view"]["pieces"]][2:] == ["@face:counter", "@settings"]
    assert "back" not in home["view"]
    assert texts(h.call("nix.iris", 1, "view.get", {"iris": "i", "language": "en"}))[2:] == ["Counter", "Settings"]


def test_without_faces_the_home_says_how_to_get_one(tmp_path):
    with started(tmp_path) as h:
        assert "Pídele a tu IA una cara para Iris y sale aquí" in texts(ask(h, "view.get"))


def test_a_face_opens_acts_and_goes_back(iris):
    h, counter = iris
    opened = ask(h, "view.act", do="@face:counter", turn="1")
    assert opened["view"]["title"] == "Contador" and texts(opened) == ["0", "+"] and opened["view"]["back"] == "@home"
    assert texts(ask(h, "view.act", do="add", value="hello", turn="2")) == ["1", "+"] and counter.acts == [("add", "hello")]
    assert texts(ask(h, "view.act", do="add", turn="2")) == ["1", "+"], "the same touch twice counts once"
    assert texts(ask(h, "view.get")) == ["1", "+"], "the place is kept here, not in the device"
    assert texts(h.call("nix.iris", 1, "view.get", {"iris": "other"}))[2:] == ["Contador", "Ajustes"], "each device its own"
    assert "Contador" in texts(ask(h, "view.act", do="@home", turn="3"))


def test_what_is_iris_s_own_never_reaches_a_face(iris):
    h, counter = iris
    ask(h, "view.act", do="add", turn="1")
    ask(h, "view.act", do="@face:counter", turn="2")
    ask(h, "view.act", do="@other", turn="3")
    assert counter.acts == []


@pytest.mark.parametrize("wrong", [{"iris": "a name"}, {"seen": 5}, {"wait": 60}, {"language": "fr"}, {"other": 1}])
def test_a_question_that_is_not_the_device_s_is_refused(iris, wrong):
    h, _ = iris
    with pytest.raises(errors.Invalid):
        h.call("nix.iris", 1, "view.get", {**ME, **wrong})


def test_a_change_reaches_a_device_that_waits_at_once(iris):
    h, counter = iris
    seen = ask(h, "view.act", do="@face:counter", turn="1")["seen"]
    thread, found = later(lambda: ask(h, "view.get", seen=seen, wait=10))
    counter.n = 7
    h.deliver("FaceChanged", {})
    thread.join(5)
    assert texts(found["answer"]) == ["7", "+"] and found["took"] < 3
    seen = found["answer"]["seen"]
    thread, found = later(lambda: ask(h, "view.get", seen=seen, wait=10))
    ask(h, "view.act", do="@home", turn="2")
    thread.join(5)
    assert "Contador" in texts(found["answer"])


def test_nothing_new_answers_without_a_view(iris):
    h, _ = iris
    seen = ask(h, "view.act", do="@face:counter", turn="1")["seen"]
    start = time.monotonic()
    assert ask(h, "view.get", seen=seen, wait=1) == {"seen": seen} and 0.9 < time.monotonic() - start < 3


def test_a_face_that_fails_is_said_and_the_way_back_stays(iris):
    h, counter = iris
    counter.broken = True
    shown = ask(h, "view.act", do="@face:counter", turn="1")
    assert texts(shown) == ["Esta cara no contesta"] and shown["view"]["back"] == "@home"


def test_a_canvas_reaches_the_new_device_with_its_pictures_and_the_old_one_is_told(drawn):
    h, device, face = drawn
    device.ask()
    shown = device.act("@face:drawing", "1")["view"]
    name = shown["canvas"][1]["image"]
    picture = h.call("nix.iris", 1, "image.get", {"iris": "iris-1", "name": name})
    assert picture.data == png() and shown["back"] == "@home" and shown["on"] == {"shake": "add"}
    with pytest.raises(errors.Invalid):
        h.call("nix.iris", 1, "image.get", {"iris": "iris-1", "name": "0" * 16})
    assert device.act("add", "2")["view"]["canvas"][0]["text"] == "1"
    old = h.call("nix.iris", 1, "view.act", {"iris": "old", "do": "@face:drawing", "turn": "1"})
    assert texts(old) == ["Esta cara necesita el programa nuevo de Iris"] and "orders" not in old and "device" not in old


def test_an_order_is_not_lost_in_a_line_that_broke(drawn):
    h, device, _ = drawn
    device.ask()
    broken, lost = later(lambda: h.call("nix.iris", 1, "view.get", {**ME, "seen": device.seen, "kept": device.kept, "device": device.said, "wait": 10}))
    thread, _found = later(lambda: device.ask(10))
    broken.join(2)
    assert lost["answer"] == {"seen": device.seen}, "the newer question took its place"
    h.call("nix.iris", 1, "device.do", {"iris": "iris-1", "do": "lit"})
    thread.join(5)
    assert device.done[0] == {"do": "lit"}


def test_iris_starts_on_the_face_the_person_chose_and_a_face_can_come_up_by_itself(drawn):
    h, device, face = drawn
    device.ask()
    h.call("nix.iris", 1, "device.set", {"iris": "iris-1", "home": "drawing"})
    assert device.ask()["view"]["canvas"] and device.view["back"] == "@faces"
    assert "Dibujo" in texts(device.act("@faces", "1")) and device.view["back"] == "@home"
    assert device.act("@home", "2")["view"]["canvas"]
    h.call("nix.iris", 1, "device.set", {"iris": "iris-1", "home": ""})
    assert "pieces" in device.ask()["view"]
    h.deliver("FaceChanged", {"show": True}, sender="drawing")
    assert "canvas" in device.ask(5)["view"]
