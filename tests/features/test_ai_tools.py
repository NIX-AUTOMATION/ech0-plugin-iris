"""The AI's tools: the guide and its example, what Iris makes of a face, and the device itself."""

import base64
import json
import re

import pytest
from given import ME, PLUGIN, Counter, Device, later, started

GUIDE = PLUGIN / "backend/adapters/guide.txt"


@pytest.fixture
def iris(tmp_path):
    with started(tmp_path) as h:
        face = Counter()
        h.add_peer("counter", {"nix.faces@1": face.table()})
        yield h, Device(h), face


def test_the_ai_reads_how_and_checks_what_it_made(iris):
    h, _, _ = iris
    assert sorted(t["name"] for t in h.tools()) == ["check", "control", "guide", "look", "show"]
    guide = h.call_tool("guide", {})["text"]
    assert "nix.faces" in guide and "FaceChanged" in guide
    # The store's archive leaves every .md file out: a guide called so is there in the repository and nowhere else.
    assert GUIDE.is_file() and not list((PLUGIN / "backend").rglob("*.md"))
    good = h.call_tool("check", {"face": "counter"})["text"]
    assert '"problems": []' in good and "Contador" in good
    assert "counter" in h.call_tool("check", {"face": "otra"})["text"]


def test_the_guide_s_example_is_a_face_without_problems(tmp_path):
    source = re.search(r"```python\n(.*?)```", GUIDE.read_text(encoding="utf-8"), re.S).group(1)
    made = {}

    class Ctx:
        data_dir = tmp_path

        def provide(self, contract, version, table):
            made[(contract, version)] = table

    space: dict = {}
    exec(source, space)  # noqa: S102 - the guide's own example
    space["setup"](Ctx())
    from backend.domain.view import clean

    face = made[("nix.faces", 1)]
    face["act"]("add")
    view, _, problems = clean(face["get"]("es"), "es", title=face["describe"]()["title"])
    assert problems == [] and view["pieces"][1]["text"] == "1" and view["title"] == "Agua"
    face["act"]("zero")
    assert face["get"]()["pieces"][1]["text"] == 0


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
    h.call_tool("show", {"view": {"canvas": [{"type": "text", "text": "Hello"}]}, "seconds": 0.3})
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


@pytest.mark.parametrize(("arguments", "said"), [
    ({"do": "explode"}, "`do` is one of"), ({"do": "sound", "sound": "moo"}, "`sound` is one of"), ({"do": "slide", "way": []}, "`way` is one of"),
    ({"language": "fr"}, "`language` is one of"), ({"home": ["x"]}, "No plugin gives"),
])
def test_what_the_ai_asks_wrong_is_said_and_nothing_is_done(iris, arguments, said):
    h, device, _ = iris
    device.ask()
    assert said in h.call_tool("control", {"light": 7, **arguments})["text"]
    device.ask()
    assert device.done == [] and json.loads(h.call_tool("control", {})["text"])["settings"]["light"] == 80


@pytest.mark.parametrize("seconds", [0, -5])
def test_a_view_shown_for_no_time_stays_the_usual_time(iris, seconds):
    """`shown` is only said of what the person can see."""
    h, device, _ = iris
    device.ask()
    shown = json.loads(h.call_tool("show", {"view": {"canvas": [{"type": "text", "text": "Hello"}]}, "seconds": seconds})["text"])
    assert shown["shown"] and device.ask()["view"]["canvas"][0]["text"] == "Hello"


def test_numbers_of_the_ai_that_are_none_are_left_out(iris):
    h, device, _ = iris
    device.ask()
    told = json.loads(h.call_tool("control", {"light": "bright", "do": "tap", "x": "left", "y": 9999})["text"])
    assert told["settings"]["light"] == 80
    device.ask()
    assert device.done[0] == {"do": "tap", "x": 233, "y": 465}
    shown = json.loads(h.call_tool("show", {"view": {"canvas": [{"type": "text", "text": "Hello"}]}, "seconds": "long", "wait": "x"})["text"])
    assert shown == {"shown": True, "problems": []}


def test_the_ai_is_told_when_iris_is_not_there(tmp_path):
    with started(tmp_path) as h:
        for tool in ("look", "show", "control"):
            assert "No Iris" in h.call_tool(tool, {"view": {}} if tool == "show" else {})["text"]
