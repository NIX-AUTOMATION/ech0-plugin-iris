"""ECH0's own screens on Iris: every page is drawn whole whatever the plugins answer, a touch changes only what it says,
and only the person's own finger carries their click on."""

import json
import re
import sys
import time
from pathlib import Path

import pytest
from ech0_plugin.testing import Harness
from world import DOOR, World

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[3]
NEW = {"version": "0.5.0", "battery": 80, "power": False, "wifi": -60, "lit": True, "free": 60000, "network": "Casa"}
ARGS = {"artifact": "a1", "notice": "n0", "package": "energy", "device": "d0", "remembered": "M1", "event": "E1", "guide": "agent:1"}


class Glass:
    """The device: it shows a view and touches what is on it."""

    def __init__(self, h, language="es"):
        self.h, self.language, self.n, self.view = h, language, 0, {}
        self.look()

    def look(self, **more):
        self.answer = self.h.call("nix.iris", 1, "view.get", {"iris": "i", "language": self.language, "device": NEW, **more}, requester=DOOR)
        self.view = self.answer.get("view") or self.view
        return self

    def touch(self, do, value="", sure=None):
        thing = next((one for one in self.view["canvas"] if one.get("do") in (do, f"@{do}")), None)
        do = thing["do"] if thing else do
        assert thing or do[0] == "@" or sure is not None, f"{do} is not on {self.place}: {self.does()}"
        self.n += 1
        operation = "view.sure" if (sure if sure is not None else (thing or {}).get("sure")) else "view.act"
        self.view = self.h.call("nix.iris", 1, operation, {"iris": "i", "language": self.language, "do": do, "value": value, "turn": str(self.n)}, requester=DOOR)["view"]
        return self

    def go(self, *pages):
        self.touch("@home")
        for page in pages:
            self.touch(f"@go:{page}", sure=True)
        return self

    @property
    def place(self):
        return self.view["place"].partition(":")[2].partition("+")[0]

    def does(self):
        """What can be touched; the `@` of Iris's own is left out."""
        return [one["do"] if one["do"] in ("@back", "@settings", "@home") else one["do"].removeprefix("@") for one in self.view["canvas"] if one.get("do")]

    def words(self):
        return [str(one["text"]) for one in self.view["canvas"] if one["type"] == "text"]


@pytest.fixture
def whole(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        yield h, World(h), Glass(h)


def part(name):
    return sys.modules[f"backend.{name}"]


def last(h, operation):
    return h.calls_to(None, operation)[-1]


def watched(monkeypatch):
    """What `clean` had to leave out of the pages."""
    found, clean = [], part("features.window.handler").clean

    def looks(*args, **kwargs):
        view, refresh, problems = clean(*args, **kwargs)
        found.extend(problems)
        return view, refresh, problems
    monkeypatch.setattr(part("features.window.handler"), "clean", looks)
    return found


@pytest.mark.parametrize(("language", "theme", "much"), [("es", "noche", True), ("en", "dia", True), ("es", "dia", False)])
def test_every_page_is_drawn_whole(tmp_path, monkeypatch, language, theme, much):
    with Harness(PLUGIN, home=tmp_path) as h:
        world, glass = World(h, much), Glass(h, language)
        world.look["theme"] = theme
        problems, pages = watched(monkeypatch), part("features.screens").PAGES
        for page in pages:
            if page in ("confirm", "waits", "found"):
                continue  # each has its own test: they come after something else
            before = len(problems)
            glass.go(f"{page}:{ARGS[page]}" if page in ARGS else page)
            assert glass.place == page and problems[before:] == [], (page, problems[before:])
            assert "No contesta ahora" not in glass.words() and "No answer now" not in glass.words(), page
            assert glass.view.get("tall", 466) <= 4000 and len(json.dumps(glass.view)) < 24_000, page
            sides = [one for one in glass.view["canvas"] if one["type"] == "text" and one.get("w", 0) > 380]
            assert sides == [], page
        assert glass.view["background"] == ("#000000" if theme == "noche" else glass.view["background"]) != ""


def test_a_part_that_is_not_there_has_no_row_and_one_that_fails_says_so(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        world = World(h, without=("nix.energy@1", "nix.guide@1", "nix.chat@1", "nix.notify@1"))
        glass = Glass(h)
        assert "go:chat" not in glass.does() and "go:notices" not in glass.does()
        assert "go:energy" not in glass.go("settings").does() and "go:guides" not in glass.go("help").does()
        assert "No contesta ahora" in glass.go("chat").words() and glass.touch("@back").place == "home"
        world.broken = True
        assert "No contesta ahora" in glass.go("memory").words()


def test_nothing_of_ech0_is_here_and_the_home_still_shows(tmp_path):
    with Harness(PLUGIN, home=tmp_path) as h:
        glass = Glass(h)
        assert glass.place == "home" and {"go:settings", "go:faces"} <= set(glass.does())


def test_back_comes_to_where_the_finger_was(whole):
    _, _, glass = whole
    glass.go("settings")
    place = glass.view["place"]
    glass.touch("go:system").touch("go:look").touch("@back")
    assert glass.place == "system"
    assert glass.touch("@back").view["place"] == place, "the device scrolls back to the same line by this name"
    assert glass.touch("@back").place == "home" and glass.touch("@back").place == "home"


def test_the_pages_of_a_list_are_one_step(whole):
    _, _, glass = whole
    glass.go("artifacts")
    first = glass.words()
    glass.touch("go:artifacts:1")
    assert glass.place == "artifacts" and glass.words() != first and {"go:artifacts:0", "go:artifacts:2"} <= set(glass.does())
    assert glass.touch("@back").place == "home"


def test_only_a_finger_changes_things(whole):
    h, world, glass = whole
    glass.go("look")
    glass.touch("theme:dia", sure=False)
    assert h.calls_to(None, "look.set") == [] and world.look["theme"] == "noche"
    glass.touch("theme:dia")
    call = last(h, "look.set")
    assert call.arguments == {"theme": "dia"} and (call.requester["who"], call.requester["click"]) == ("owner", True)
    assert glass.view["background"] != "#000000", "the glass changes with the panel"


def test_every_change_outside_iris_asks_for_a_finger(whole):
    _, _, glass = whole
    screens = part("features.screens")
    own = {"only", "find", "recall", "whose", "light", "volume", "dark", "reach", "language", "step"}
    assert set(screens.ACTS) - screens.SURE == own, "what only moves Iris's own pages and settings"
    for page in ("home", "settings", "tell", "chat", "topics", "manner", "models", "tools", "help", "package:energy", "artifact:a1", "notices"):
        for one in glass.go(page).view["canvas"]:
            do = str(one.get("do", ""))
            name, sure = do.removeprefix("@").partition(":")[0], one.get("sure", False)
            assert sure == (name in screens.SURE or do.removeprefix("@") in screens.OWN), one
            assert not sure or do.startswith("@"), one


def test_a_look_never_carries_the_person(whole):
    h, _, glass = whole
    for page in ("home", "chat", "store", "settings", "system", "notices", "memory"):
        glass.go(page)
    glass.look()
    asked = [call for call in h.calls_to() if call.operation not in ("read",)]
    assert asked and {json.dumps(call.requester) for call in asked} == {'{"who": "plugin"}'}


def test_nobody_else_can_put_a_change_under_the_finger(whole):
    """A touch of what a face or the AI showed, that arrives when an own page is back: it is a word like any other."""
    h, world, glass = whole
    glass.go("look")
    for operation, do in (("view.sure", "theme:dia"), ("view.act", "@theme:dia"), ("view.act", "theme:dia")):
        glass.h.call("nix.iris", 1, operation, {"iris": "i", "do": do, "turn": operation + do}, requester=DOOR)
    assert h.calls_to(None, "look.set") == []
    clean = part("domain.view").clean
    view, _, problems = clean({"canvas": [{"type": "box", "y": 233, "w": 90, "h": 90, "do": "@theme:dia", "sure": True}]}, "es")
    assert not any(str(one.get("do", "")).startswith("@") for one in view["canvas"])
    assert any("Iris's own" in problem for problem in problems)


def test_the_account_is_read_with_the_person_s_finger(whole):
    h, _, glass = whole
    glass.go("settings").touch("go:account", sure=False)
    assert glass.place == "settings"
    glass.touch("go:account")
    assert "Ana Ejemplo" in glass.words() and last(h, "details.get").requester["who"] == "owner"
    n = len(h.calls_to(None, "details.get"))
    assert "Ana Ejemplo" in glass.look().words() and len(h.calls_to(None, "details.get")) == n, "kept while the page is on"


def test_talking_with_the_ai(whole):
    h, world, glass = whole
    glass.go("chat")
    assert glass.view["start"] == "end" and any("• Uno" in words for words in glass.words()), "without the signs of Markdown"
    glass.touch("say", "hola")
    assert last(h, "turn.send").arguments == {"text": "hola"}
    world.turn = {"id": "t1", "said": "hola", "text": "", "done": False, "steps": [{"kind": "read", "detail": "/a/notas.md"}], "asking": []}
    h.deliver("SoulChanged", {})  # what it kept of the answers before is old
    glass.look()
    assert "Leyendo notas.md" in glass.words() and glass.view["awake"] is True and "stop:t1" in glass.does() and "say" not in glass.does()
    world.turn["asking"] = [{"id": "q1", "tool": "Bash", "kind": "run", "detail": "rm -rf ~/x", "always": True}]
    time.sleep(0.7)
    glass.look()
    assert "rm -rf ~/x" in glass.words() and glass.view["sound"] and glass.view["wake"] is True
    glass.touch("allow_once:t1:q1", sure=False)
    assert h.calls_to(None, "turn.answer") == [], "the AI cannot allow itself"
    glass.touch("allow_once:t1:q1")
    assert last(h, "turn.answer").arguments == {"id": "t1", "ask": "q1", "answer": "allow"} and last(h, "turn.answer").requester["click"] is True


def test_what_is_allowed_is_what_shows_to_its_end(whole):
    h, world, glass = whole
    for command, shows in (("echo " + "abcdefghij " * 24 + "; rm -rf ~/todo", True), ("echo " + "abcdefghij " * 40, False), ("a\n" * 60 + "rm", False), ("echo 你好", False)):
        world.turn = {"id": "t1", "said": "x", "text": "", "done": False, "steps": [], "asking": [{"id": "q1", "kind": "run", "detail": command, "always": True, "covers": ["echo", "rm"]}]}
        h.deliver("SoulChanged", {})
        glass.go("chat")
        allowed = {one.partition(":")[0] for one in glass.does()} & {"allow_once", "always"}
        assert bool(allowed) == shows
        if shows:
            assert command.strip() in glass.words() and "Permitir siempre: echo, rm" in glass.words()


def test_installing_goes_as_in_the_panel(whole):
    h, _, glass = whole
    glass.go("store").touch("go:package:t3").touch("ask_install:t3")
    assert glass.place == "confirm" and any("puede leer y cambiar todo" in words for words in glass.words())
    assert h.calls_to(None, "packages.install") == []
    glass.touch("install")
    call = last(h, "packages.install")
    assert (call.arguments["token"], call.arguments["name"]) == ("t1", "reloj") and call.requester["click"] is True
    assert glass.place == "waits" and glass.view["sound"] and glass.touch("@back").place == "package"
    glass.touch("@back").touch("find", "cosas")
    assert glass.place == "found" and last(h, "catalog.list").arguments["q"] == "cosas"


def test_what_the_store_refuses_or_sells_has_no_install(whole):
    _, world, glass = whole
    world.confirmation["refusal"] = both = {"es": "no", "en": "no"}
    glass.go("package:t3").touch("ask_install:t3")
    assert "install" not in glass.does() and both
    assert "ask_install:caro" not in glass.go("package:caro").does()


def test_what_only_the_computer_may_do_is_refused_from_elsewhere(whole):
    h, _, glass = whole
    glass.go("package:energy")
    glass.h.call("nix.iris", 1, "view.sure", {"iris": "i", "do": "@power:energy", "turn": "far"}, requester={**DOOR, "via": "tunnel", "off_computer": True})
    assert h.calls_to(None, "packages.stop") == []
    glass.touch("power:energy")
    assert last(h, "packages.stop").arguments == {"name": "energy"}


def test_iris_cannot_put_itself_out(whole):
    _, _, glass = whole
    assert "power:iris" not in glass.go("package:iris").does()


def test_something_that_waits_for_the_computer_says_how_it_ended(whole):
    _, world, glass = whole
    glass.go("plugins")
    world.slow, world.broken = 1.5, True
    glass.touch("update_all")
    assert glass.place == "waits" and glass.view["awake"] is True and "@back" in glass.does()
    until = time.monotonic() + 8
    while "No se hizo" not in glass.look().words():
        assert time.monotonic() < until
        time.sleep(0.1)


def test_a_new_notice_shows_and_sounds_once(whole):
    _, world, glass = whole
    glass.go("settings")
    glass.look()
    world.latest += 1
    time.sleep(1.1)
    glass.look(seen=glass.answer["seen"], kept=glass.answer["device"]["kept"], wait=10)
    assert "Llegó algo" in glass.words() and glass.view["sound"] and glass.view["wake"] is True
    time.sleep(3.1)
    assert "Llegó algo" not in glass.look().words() and "sound" not in glass.view
    world.latest, world.dnd = world.latest + 1, True
    time.sleep(2.1)
    assert "sound" not in glass.look().view, "not when the person said not to disturb"


def test_opening_a_notice_reads_it(whole):
    h, _, glass = whole
    glass.go("notices").touch("go:notice:n0")
    assert last(h, "read").arguments == {"id": "n0"} and "go:chat" in glass.does()


def test_a_face_never_gets_the_person_s_click(whole):
    h, _, glass = whole
    h.add_peer("reloj", {"nix.faces@1": {"describe": lambda: {"title": {"es": "Reloj", "en": "Clock"}}, "act": lambda **_: None,
                                        "get": lambda language="es": {"canvas": [{"type": "box", "y": 233, "w": 90, "h": 90, "do": "go", "sure": True, "color": "#ffffff"}]}}})
    glass.go("faces").touch("go:face:reloj").touch("go")
    assert last(h, "act").requester == {"who": "plugin"}
    assert glass.touch("@back").place == "faces"


def test_an_older_program_has_the_simple_home(whole):
    h, _, _ = whole
    old = h.call("nix.iris", 1, "view.get", {"iris": "old", "device": {**NEW, "version": "0.4.1"}})["view"]
    assert "place" not in old and any(str(one.get("do", "")).startswith("@") for one in old["canvas" if "canvas" in old else "pieces"])


def test_iris_asks_what_the_plugins_give_and_as_their_connectors_say():
    """Against the real plugins of the repository: each operation exists, and one that a page may do only on the computer
    goes by `do_here`."""
    if not (REPO / "plugins").is_dir():
        pytest.skip("the other plugins are not here")
    given = {}
    for file in (REPO / "plugins").glob("*/connector.json"):
        for contract in json.loads(file.read_text(encoding="utf-8"))["contracts"]:
            given.update({(contract["name"], one["name"]): one for one in contract["operations"]})
    elsewhere = "".join(file.read_text(encoding="utf-8") for file in (REPO / "plugins").glob("*/backend/**/*.py"))
    asked = set()
    for file in (PLUGIN / "backend/features/screens").glob("*.py"):
        code = file.read_text(encoding="utf-8").replace("(STORE, ", '("nix.marketplace", ')
        for how, contract, operation in re.findall(r'(\w*)\(\s*"(nix\.\w+)(?:@\d)?",\s*"([a-z_.]+)"', code):
            asked.add((contract, operation))
            one = given.get((contract, operation))
            assert one or f'"{operation}"' in elsewhere, (file.name, contract, operation)
            if one and one["kind"] == "write":
                assert how in ("try_", "do", "do_here", "write"), (file.name, how, operation)
                assert one.get("where") != "this_computer" or how == "do_here", (file.name, operation)
    assert len(asked) > 40
