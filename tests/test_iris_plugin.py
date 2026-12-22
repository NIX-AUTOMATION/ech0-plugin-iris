"""The real plugin folder under ech0_plugin.testing's fake base, with faces of pretend plugins."""

import re
import threading
import time
from pathlib import Path

import pytest
from ech0_plugin import errors
from ech0_plugin.testing import Harness

PLUGIN = Path(__file__).resolve().parents[1]
ME = {"iris": "iris-1", "language": "es"}


class Counter:
    """A face as a person's plugin gives it."""

    def __init__(self, title="Contador"):
        self.n, self.title, self.broken, self.acts = 0, title, False, []

    def table(self):
        return {"describe": lambda: {"title": {"es": self.title, "en": "Counter"}}, "get": self.get, "act": self.act}

    def get(self, language="es"):
        if self.broken:
            raise errors.Failed("no")
        return {"pieces": [{"type": "text", "text": self.n, "size": "huge"}, {"type": "button", "text": "+", "do": "add"}]}

    def act(self, do, value="", language="es"):
        self.acts.append((do, value))
        self.n += 1


def texts(answer):
    return [p.get("text") for p in answer["view"]["pieces"]]


@pytest.fixture
def iris(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        counter = Counter()
        h.add_peer("contador", {"nix.faces@1": counter.table()})
        yield h, counter


def ask(h, operation, **arguments):
    return h.call("nix.iris", 1, operation, {**ME, **arguments})


def test_the_home_has_the_time_and_every_face_by_its_title(iris):
    h, _ = iris
    home = ask(h, "view.get")
    assert re.fullmatch(r"\d\d:\d\d", texts(home)[0]) and texts(home)[2:] == ["Contador", "Ajustes"]
    assert [p.get("do") for p in home["view"]["pieces"]][2:] == ["@face:contador", "@settings"]
    assert "back" not in home["view"]
    assert texts(h.call("nix.iris", 1, "view.get", {"iris": "i", "language": "en"}))[2:] == ["Counter", "Settings"]


def test_without_faces_the_home_says_how_to_get_one(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        assert "Pídele a tu IA una cara para Iris y sale aquí" in texts(ask(h, "view.get"))


def test_a_face_opens_acts_and_goes_back(iris):
    h, counter = iris
    opened = ask(h, "view.act", do="@face:contador", turn="1")
    assert opened["view"]["title"] == "Contador" and texts(opened) == ["0", "+"] and opened["view"]["back"] == "@home"
    assert texts(ask(h, "view.act", do="add", value="hola", turn="2")) == ["1", "+"] and counter.acts == [("add", "hola")]
    assert texts(ask(h, "view.act", do="add", turn="2")) == ["1", "+"], "the same touch twice counts once"
    assert texts(ask(h, "view.get")) == ["1", "+"], "the place is kept here, not in the device"
    assert texts(h.call("nix.iris", 1, "view.get", {"iris": "other"}))[2:] == ["Contador", "Ajustes"], "each device its own"
    assert "Contador" in texts(ask(h, "view.act", do="@home", turn="3"))


def test_what_is_iris_s_own_never_reaches_a_face(iris):
    h, counter = iris
    ask(h, "view.act", do="add", turn="1")
    ask(h, "view.act", do="@face:contador", turn="2")
    ask(h, "view.act", do="@other", turn="3")
    assert counter.acts == []


@pytest.mark.parametrize("wrong", [{"iris": "a name"}, {"seen": 5}, {"wait": 60}, {"language": "fr"}, {"other": 1}])
def test_a_question_that_is_not_the_device_s_is_refused(iris, wrong):
    h, _ = iris
    with pytest.raises(errors.Invalid):
        h.call("nix.iris", 1, "view.get", {**ME, **wrong})


def waits(h, seen, wait=10):
    found = {}

    def look():
        start = time.monotonic()
        found["answer"] = ask(h, "view.get", seen=seen, wait=wait)
        found["took"] = time.monotonic() - start

    thread = threading.Thread(target=look)
    thread.start()
    time.sleep(0.4)
    return thread, found


def test_a_change_reaches_a_device_that_waits_at_once(iris):
    h, counter = iris
    seen = ask(h, "view.act", do="@face:contador", turn="1")["seen"]
    thread, found = waits(h, seen)
    counter.n = 7
    h.deliver("FaceChanged", {})
    thread.join(5)
    assert texts(found["answer"]) == ["7", "+"] and found["took"] < 3
    thread, found = waits(h, found["answer"]["seen"])
    ask(h, "view.act", do="@home", turn="2")
    thread.join(5)
    assert "Contador" in texts(found["answer"])


def test_nothing_new_answers_without_a_view(iris):
    h, _ = iris
    seen = ask(h, "view.act", do="@face:contador", turn="1")["seen"]
    start = time.monotonic()
    assert ask(h, "view.get", seen=seen, wait=1) == {"seen": seen} and 0.9 < time.monotonic() - start < 3


def test_a_face_that_fails_is_said_and_the_way_back_stays(iris):
    h, counter = iris
    counter.broken = True
    shown = ask(h, "view.act", do="@face:contador", turn="1")
    assert texts(shown) == ["Esta cara no contesta"] and shown["view"]["back"] == "@home"


def test_the_ai_reads_how_and_checks_what_it_made(iris):
    h, _ = iris
    assert sorted(t["name"] for t in h.tools()) == ["check", "control", "guide", "look", "show"]
    guide = h.call_tool("guide", {})["text"]
    assert "nix.faces" in guide and "FaceChanged" in guide
    # The store's archive leaves every .md file out: a guide called so is there in the repository and nowhere else.
    assert (PLUGIN / "backend" / "guide.txt").is_file() and not list((PLUGIN / "backend").rglob("*.md"))
    good = h.call_tool("check", {"face": "contador"})["text"]
    assert '"problems": []' in good and "Contador" in good
    assert "contador" in h.call_tool("check", {"face": "otra"})["text"]


def test_the_guide_s_example_is_a_face_without_problems(tmp_path):
    source = re.search(r"```python\n(.*?)```", (PLUGIN / "backend" / "guide.txt").read_text(encoding="utf-8"), re.S).group(1)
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
