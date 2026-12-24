"""The free canvas: what passes, what is said about the rest, and that nothing out of bounds reaches the device."""

import base64
import json
import zlib

import pytest
from backend.domain import canvas, settings, sounds
from backend.domain.glass import picture
from backend.domain.png import size_of
from backend.domain.view import BYTES_MOST, clean, seal
from given import png


def one(thing, **view):
    made, _, problems = clean({"canvas": [thing], **view})
    return made["canvas"], problems


GOOD = [
    {"type": "text", "text": {"es": "Hola", "en": "Hi"}, "y": 100, "size": 90, "weight": "light", "color": "#FF8800", "align": "left", "x": 40, "w": 300},
    {"type": "text", "count": {"from": 300}, "end": "over", "size": 80},
    {"type": "box", "x": 100, "y": 100, "w": 80, "h": 80, "radius": 40, "fill": "live", "line": "#000000", "thick": 3, "do": "a", "hold": "b", "id": "ball", "glide": 300},
    {"type": "arc", "r": 226, "from": -135, "to": 90, "thick": 12, "color": "warn", "round": True,
     "move": {"what": "to", "to": 135, "ms": 900, "repeat": True, "back": True, "ease": "both"}},
    {"type": "line", "points": [[0, 0], [100, 50.4]], "thick": 3, "color": "ink"},
    {"type": "slider", "w": 260, "h": 60, "value": 40, "do": "light"},
    {"type": "dial", "r": 220, "from": -135, "to": 135, "value": 40, "do": "dial"},
]


def test_every_kind_passes_without_a_word():
    view, refresh, problems = clean({"canvas": GOOD, "background": "#102030", "tall": 900, "awake": True, "wake": True, "sound": "ding",
                                     "on": {"tap": "t", "shake": "s", "lower": "l"}, "back": "b", "refresh": 7}, "en", title="Mine")
    assert problems == [] and refresh == 7 and len(view["canvas"]) == len(GOOD)
    text, count, box, arc, line, *_ = view["canvas"]
    assert text["text"] == "Hi" and text["color"] == "#ff8800" and text["align"] == "left"
    assert count["count"] == {"from": 300, "to": 0} and count["end"] == "over" and "text" not in count
    assert box["fill"] == canvas.TONES["live"] and box["glide"] == 300 and box["do"] == "a"
    assert arc["move"] == [{"what": "to", "to": 135, "ms": 900, "repeat": True, "back": True, "ease": "both"}]
    assert line["points"] == [[0, 0], [100, 50]]
    assert view["on"] == {"tap": "t", "shake": "s", "lower": "l"} and view["sound"] == sounds.NAMED["ding"]
    assert view["background"] == "#102030" and view["tall"] == 900 and view["awake"] and view["wake"]


@pytest.mark.parametrize(("thing", "said"), [
    ("x", "type"), ({"type": "star"}, "type"), ({"type": "box", "h": 5}, "needs `w`"), ({"type": "box", "w": 9, "h": 9}, "to be seen"),
    ({"type": "text"}, "needs `text`"), ({"type": "text", "text": "a", "color": "red"}, "colour"), ({"type": "text", "text": "a", "size": 999}, "goes from"),
    ({"type": "text", "text": "a", "x": "left"}, "number"), ({"type": "text", "text": "a", "shadow": 1}, "shadow"), ({"type": "text", "text": "a", "weight": "bold"}, "weight"),
    ({"type": "text", "text": "a", "glide": 100}, "needs an `id`"), ({"type": "text", "text": "a", "id": "a b"}, "short word"),
    ({"type": "text", "text": "a", "move": {"what": "turn", "to": 1, "ms": 100}}, "what"), ({"type": "text", "text": "a", "move": {"what": "x", "to": 1}}, "needs `ms`"),
    ({"type": "text", "text": "a", "move": {"what": "x", "to": 1, "ms": 100, "ease": "jump"}}, "ease"), ({"type": "line", "points": [[1, 1]]}, "points"),
    ({"type": "line", "points": [[1, 1], [2, True]]}, "points"), ({"type": "slider", "w": 9, "h": 9, "value": 1}, "needs `do`"),
    ({"type": "box", "w": 9, "h": 9, "fill": "ink", "do": "@settings"}, "Iris's own"), ({"type": "text", "count": 5}, "count"),
    ({"type": "text", "text": "a", "color": "#ff8800\n"}, "colour"), ({"type": "text", "text": "a", "id": "ball\n"}, "short word"),
    ({"type": "arc", "r": float("inf")}, "number"), ({"type": "arc", "r": 10**400}, "number"), ({"type": "line", "points": [[1, 1], [2, float("nan")]]}, "points"),
    ({"type": "text", "count": {"from": 5}, "end": ""}, "`do`"), ({"type": "image", "png": "aaaa"}, "PNG"), ({"type": "image"}, "PNG"), ({"type": "arc", "r": float("nan")}, "number"),
])
def test_each_mistake_is_said(thing, said):
    _, problems = one(thing)
    assert any(said in p for p in problems), problems


def test_every_number_is_inside_its_bounds():
    for kind, bounds in canvas.NUMBERS.items():
        base = next((dict(g) for g in GOOD if g["type"] == kind), {"type": "image", "png": base64.b64encode(png()).decode()})
        for key, (least, most, _) in bounds.items():
            for wild in (-10**9, 10**9, 1e300):
                made, _ = one({**base, key: wild})
                assert all(least <= m.get(key, least) <= most for m in made)


def test_a_picture_goes_by_its_name_and_is_kept_once():
    kept = {}
    data = png()
    thing = {"type": "image", "png": base64.b64encode(data).decode(), "turn": 45, "scale": 200}
    view, _, problems = clean({"canvas": [thing, thing]}, keep=kept.__setitem__)
    name = view["canvas"][0]["image"]
    assert problems == [] and kept == {name: data} and len(name) == 16 and "png" not in view["canvas"][0]
    big = {"type": "image", "png": base64.b64encode(png(500, 10)).decode()}
    assert "at most 466" in clean({"canvas": [big]})[2][0]
    assert "at most 24 pictures" in clean({"canvas": [thing] * 26})[2][0]


def test_a_canvas_is_never_too_much_for_the_device():
    long = {"type": "line", "points": [[i, 4000] for i in range(60)]}
    view, _, problems = clean({"canvas": [long] * 200, "pieces": []})
    assert len(view["canvas"]) <= canvas.THINGS_MOST and len(json.dumps(view)) <= BYTES_MOST * 1.2 and len(problems) >= 2
    assert "goes with a `canvas`" in clean({"pieces": [], "tall": 900})[2][0]


@pytest.mark.parametrize("wrong", [{"on": {"kick": "x"}}, {"on": 3}, {"sound": "moo"}, {"sound": [[5, 100]]}, {"sound": [[440, 9000]]}, {"sound": [[float("nan"), 100]]}, {"sound": [[440, float("inf")]]}, {"background": "blue"}])
def test_what_happens_to_the_whole_glass_is_checked_too(wrong):
    view, _, problems = clean({"canvas": [], **wrong})
    assert problems and not set(wrong) & set(view)


def test_the_settings_stay_inside_their_bounds():
    kept = settings.settle({"light": 900, "dark_after": 3, "volume": -4, "language": "fr", "reach": 1, "home": 7, "x": 1})
    assert kept == {**settings.USUAL, "light": 100, "dark_after": 10, "volume": 0}
    carried = settings.carried(settings.USUAL)
    assert "home" not in carried and "language" not in carried and carried["kept"] != settings.carried({**settings.USUAL, "light": 7})["kept"]
    assert settings.carried({**settings.USUAL, "home": "x"}) == carried, "where it starts is not the device's business"


def test_the_glass_becomes_a_round_picture():
    made = picture(bytes((255, 0x00, 0xF8)) + bytes((255, 0x1F, 0x00)) + bytes((255, 0, 0)) * 2, 32)
    assert made.startswith(b"\x89PNG") and size_of(made) == (32, 32)
    raw = zlib.decompress(made[made.index(b"IDAT") + 4:made.index(b"IEND") - 8])
    middle, corner = raw[(4 * 32 + 1) * 4 + 1 + 4 * 16:][:4], raw[1:5]
    assert middle == bytes((255, 0, 0, 255)) and corner == bytes(4)
    assert picture(b"abc", 32) is None and picture(b"ab", 32) is None and picture(b"", 9999) is None


def test_a_small_answer_that_says_too_many_pixels_is_not_unfolded(monkeypatch):
    """700 KB can say 60 million pixels: they are counted first."""
    monkeypatch.setattr("backend.domain.glass.struct", None)
    assert picture(bytes((255, 1, 2)) * 200_000, 466) is None


def test_a_count_whose_end_is_no_action_has_none():
    made, _ = one({"type": "text", "count": {"from": 5}, "end": ""})
    assert "end" not in made[0], "the device would send it, and be refused"


def test_what_cannot_be_sent_never_gets_into_a_view():
    view, _, problems = clean({"canvas": [{"type": "box", "w": 9, "h": 9, "fill": "ink", "do": "\ud83d"}], "back": "\ud83d"})
    assert len(problems) == 2 and "do" not in view["canvas"][0] and "back" not in view and seal(view)


def test_a_setting_that_is_no_number_stays_as_usual():
    assert settings.settle({"light": float("nan"), "volume": float("inf"), "dark_after": True}) == settings.USUAL
