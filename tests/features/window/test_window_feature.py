"""features/window over fakes: the faces by their titles, which one is on, and what a touch on a face does."""

from __future__ import annotations

from backend.adapters.devices import Devices
from backend.features.window.handler import Window
from fakes import LOG, FakeDeviceFile, FakeDoor, FakeFaces, FakeScreens


def _window(faces, caller=None):
    devices = Devices(FakeDeviceFile(), LOG, lambda: None)
    window = Window(faces, FakeDoor(caller), devices, LOG, lambda glass: FakeScreens())
    one = devices.of("iris-1")
    one.said = {"version": "0.4.0"}
    return window, devices, one


def test_every_face_but_its_own_by_title():
    faces = FakeFaces({"iris": {"title": {"es": "Inicio"}}, "zeta": {"title": {"es": "Reloj"}},
                       "alpha": {"title": {"es": "Tiempo"}}, "mute": {}}, down={"mute"})
    window, _devices, _one = _window(faces)
    assert window.faces("es") == [("mute", "mute", ""), ("zeta", "Reloj", ""), ("alpha", "Tiempo", "")]


def test_a_face_that_says_show_is_put_on_and_one_taken_out_is_left():
    faces = FakeFaces({"clock": {"title": {"es": "Reloj"}}})
    window, _devices, one = _window(faces, caller="clock")
    window.told({"show": True})
    assert one.face == "clock" and window.where(one) == "clock"
    del faces.faces["clock"]
    assert window.where(one) == "" and one.face == ""


def test_a_touch_on_a_face_goes_to_that_face_as_this_plugin():
    faces = FakeFaces({"clock": {"title": {"es": "Reloj"}}})
    window, _devices, one = _window(faces)
    one.face = "clock"
    window.act("iris-1", "next", value="1")
    assert faces.acted == [("clock", {"do": "next", "value": "1", "language": "es"})]
