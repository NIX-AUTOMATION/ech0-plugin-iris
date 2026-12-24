"""The page Iris of ECH0's settings: what it shows of a device, and what a finger or the keyboard asks of it."""

from pathlib import Path

import pytest
from ech0_plugin.testing import node, run_screen
from given import PLUGIN

pytestmark = pytest.mark.skipif(node() is None, reason="a page's tests need Node")

SETTINGS = {"light": 80, "dark_after": 60, "volume": 60, "language": "own", "reach": False, "home": ""}
ONE = {"iris": "iris-1", "name": "", "here": True, "new": True, "lit": True, "face": "Home", "battery": 80, "power": False, "network": "Attic", "bars": 3,
       "version": "0.5.0", "newer": "", "updating": False, "glass": 0, "at": 1767225600000, "settings": SETTINGS}


def page(*devices, lang="en", steps=(), view="", then=(), answers=None):
    lists = [{"devices": list(found), "faces": [{"plugin": "water", "title": "Water"}]} for found in (devices, *then)]
    return run_screen(Path(__file__).with_name("screen_harness.js"), PLUGIN / "ui/screen.js",
                      {"lang": lang, "lists": lists, "steps": list(steps), "view": view, "answers": answers or {}})


def asked(shown, operation="device.do"):
    return [args for name, args in shown["calls"] if name == f"nix.iris@1 {operation}"]


@pytest.mark.parametrize(("lang", "words"), [("es", ("Pantalla", "Seguir atenta", "Olvidarla", "muy buena señal")), ("en", ("Screen", "Keep listening", "Forget it", "very good signal"))])
def test_a_device_is_shown_in_the_person_s_language(lang, words):
    shown = page(ONE, lang=lang)
    assert all(one in shown["words"] for one in words) and shown["title"] == "Iris" and shown["back"] == "/v1/ajustes"
    assert asked(shown, "device.watch") == [{"iris": "iris-1"}]


def test_nobody_yet_several_and_one_that_is_away():
    assert "No Iris has come in yet" in page()["words"]
    several = page({**ONE, "name": "Kitchen"}, {**ONE, "iris": "iris-2222"})
    assert "Kitchen" in several["words"] and "Iris · 2222" in several["words"]
    away = page({**ONE, "here": False}, steps=[["key", "Enter"], ["finger", [9, 9], [9, 9]]])
    assert "Not listening" in away["words"] and asked(away) == [], "a glass that is away takes no touch"


def test_a_finger_on_the_picture_is_a_finger_on_the_device():
    shown = page(ONE, steps=[["finger", [50, 60], [52, 61]], ["finger", [180, 100], [60, 104]], ["finger", [100, 60], [100, 160]]])
    assert asked(shown) == [{"iris": "iris-1", "do": "tap", "x": 100, "y": 120}, {"iris": "iris-1", "do": "slide", "way": "left"}, {"iris": "iris-1", "do": "slide", "way": "down"}]


def test_the_keyboard_alone_touches_and_slides():
    shown = page(ONE, steps=[["key", "ArrowDown"], ["key", "ArrowLeft"], ["key", "Enter"], ["key", "Enter", {"repeat": True}], ["key", "ArrowRight", {"shiftKey": True}],
                             ["key", "ArrowUp", {"metaKey": True}], ["key", "Tab"]])
    assert asked(shown) == [{"iris": "iris-1", "do": "tap", "x": 209, "y": 257}, {"iris": "iris-1", "do": "slide", "way": "right"}]


def test_forgetting_takes_two_presses_one_after_the_other():
    left = page(ONE, steps=[["press", "Forget"], ["leave", "Yes, forget it"], ["press", "Forget"]])
    assert asked(left, "device.forget") == [], "one press today and another later are not two in a row"
    assert asked(page(ONE, steps=[["press", "Forget"], ["press", "Yes, forget it"]]), "device.forget") == [{"iris": "iris-1"}]


def test_a_setting_is_sent_and_news_do_not_draw_the_page_again():
    shown = page(ONE, steps=[["slider", "light", 35], ["news", 1]], then=[({**ONE, "battery": 41, "glass": 5, "settings": {**SETTINGS, "light": 35}},)])
    assert asked(shown, "device.set") == [{"iris": "iris-1", "light": 35}] and "41 %" in shown["words"]
    picture = next(one["a"] for one in walk(shown["page"]) if one["t"] == "img")
    slider = next(one["a"] for one in walk(shown["page"]) if one["a"].get("data-iris-set") == "light")
    assert "hidden" not in picture and slider["value"] == "35", "the control under the finger stays as it was left"


def walk(node):
    if isinstance(node, dict):
        yield node
        for child in node["c"]:
            yield from walk(child)


def test_an_address_that_is_written_wrong_shows_the_list():
    assert "Iris · 2222" in page(ONE, {**ONE, "iris": "iris-2222"}, view="una/%E0%A4%A")["words"]


def test_an_error_is_said():
    shown = page(ONE, answers={"nix.iris@1 devices.list": {"$error": {"message": "off", "status": 503, "problem": "unavailable"}}})
    states = [one["a"] for one in walk(shown["page"]) if one["t"] == "gr-state"]
    assert states == [{"heading": "Your Iris could not be read", "kind": "error"}]


def value_of(shown, label):
    return next(one["a"]["value"] for one in walk(shown["page"]) if one["a"].get("aria-label", one["a"].get("label")) == label)


def test_a_setting_that_was_not_kept_goes_back_to_what_is():
    shown = page(ONE, steps=[["slider", "light", 35]], answers={"nix.iris@1 device.set": {"$error": {"message": "off", "status": 503, "problem": "unavailable"}}})
    assert asked(shown, "device.set") == [{"iris": "iris-1", "light": 35}] and value_of(shown, "Brightness") == "80"


def test_a_time_that_your_ai_chose_shows_as_it_is():
    shown = page(ONE, steps=[["news", 1]], then=[({**ONE, "settings": {**SETTINGS, "dark_after": 45}},)])
    assert value_of(shown, "Goes dark by itself") == "45" and "After 45 seconds" in shown["words"]
