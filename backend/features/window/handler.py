"""`nix.iris@1`, the device's side: what Iris shows now, what a touch does, its pictures and its glass. The device keeps
nothing: where the person is lives here.

`view.get` waits until there is something new, so a change in a plugin, a setting or an order reaches the device at
once. `view.act` answers with what to draw after the touch; the same `turn` twice (the answer was lost) acts once.

`view.sure` is a touch the device swears was a finger on its glass (the AI can touch Iris too: `iris__control`). Only such
a touch, and only on Iris's own screens (features/screens, handed in by setup), carries the person's click on to the rest of ECH0; a face of another
plugin never gets it.
"""

from __future__ import annotations

import base64
import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

from ech0_plugin import File, errors

from ...domain import home
from ...domain.glass import png
from ...domain.settings import carried
from ...domain.view import LANGUAGES, clean, seal, words
from ...ports import FACES, VERSION, Device, Devices, Door, Faces  # noqa: F401  (FACES, VERSION: their old home)

WAIT_MOST = 25.0
ACT_TIMEOUT = 20.0
GET_TIMEOUT = 8.0
DESCRIBE_TIMEOUT = 3.0
AGAIN = 5.0          # seconds before a face that failed is asked again
CALLED = 3.0         # seconds between looks at whether a notice came, while nothing else happens
BACK, OPEN = "@back", "go:face:"


class Window:
    def __init__(self, faces: Faces, door: Door, devices: Devices, log: Any, screens: Callable[[Window], Any],
                 now: Callable[[], datetime] = datetime.now) -> None:
        """`screens`: makes ECH0's own screens on Iris for this window (features/screens' Screens, from setup)."""
        self.face_door, self.door, self.log = faces, door, log
        self.devices = devices
        self.now = now
        self.screens = screens(self)

    def told(self, payload: Any = None) -> None:
        """`FaceChanged`: a face looks different. With {"show": true} it is put on the glass."""
        plugin = self.door.caller()
        if isinstance(payload, dict) and payload.get("show") is True and plugin in self.face_door.listed():
            for device in list(self.devices.all.values()):
                device.face, device.shown = plugin, None
        self.devices.tell()

    # ---- the contract ------------------------------------------------------------------------------------------------

    def get(self, iris: str, language: str = "es", seen: str = "", wait: float = 0, kept: str = "",
            device: dict[str, Any] | None = None) -> dict[str, Any]:
        one, until = self.devices.of(iris), time.monotonic() + min(max(float(wait), 0), WAIT_MOST)
        if device is None:
            one.said = {}  # its program is from before 0.4.0
        one.language = language
        self.devices.heard(one, device)
        with self.devices.changed:
            one.asking += 1
            one.question += 1
            mine = one.question
            self.devices.changed.notify_all()
        try:
            while True:
                version = self.devices.version
                view, refresh = self.draw(one, language)
                if mine != one.question:
                    return {"seen": seen or seal(view)}
                answer, news = self._answer(one, view, seen, kept)
                left = until - time.monotonic()
                if news or left <= 0 or self.devices.over:
                    return answer
                if one.shown:
                    refresh = min(refresh or WAIT_MOST, max(one.shown[1] - time.monotonic(), 0) + 0.02)
                again = time.monotonic() + (left if refresh is None else min(left, refresh))
                own = one.whole and not one.shown and not self.where(one)
                while (left := again - time.monotonic()) > 0:
                    with self.devices.changed:
                        if self.devices.version != version or self.devices.over or mine != one.question:
                            break
                        self.devices.changed.wait(min(left, CALLED) if own else left)
                    if own and self.screens.called(one):
                        break
        finally:
            with self.devices.changed:
                one.asking -= 1
            if mine == one.question:
                one.heard = time.monotonic()
                self.devices.left(one)

    def _answer(self, one: Device, view: dict[str, Any], seen: str, kept: str) -> tuple[dict[str, Any], bool]:
        """The answer, and whether it brings anything the device does not have."""
        answer: dict[str, Any] = {"seen": seal(view)}
        if answer["seen"] != seen:
            answer["view"] = view
        if one.new:
            self.devices.drew(one, answer["seen"])
            behaviour = carried(one.settings)
            if behaviour["kept"] != kept:
                answer["device"] = behaviour
            orders = self.devices.take(one)
            if orders:
                answer["orders"] = orders
        return answer, len(answer) > 1

    def sure(self, iris: str, do: str, language: str = "es", value: str = "", turn: str = "") -> dict[str, Any]:
        return self.act(iris, do, language, value, turn, sure=True)

    def act(self, iris: str, do: str, language: str = "es", value: str = "", turn: str = "", sure: bool = False) -> dict[str, Any]:
        one = self.devices.of(iris)
        self.devices.heard(one, None)
        if not turn or turn != one.turn:
            one.turn = turn
            try:
                self._carry(one, do, value, language, sure)
            finally:
                self.devices.tell()
        view, _ = self.draw(one, language, self.door.requester())
        found = {"seen": seal(view), "view": view}
        if one.new:
            self.devices.drew(one, found["seen"])
        return found

    def image(self, iris: str, name: str) -> Any:
        data = self.devices.pictures.get(name)
        if data is None:
            raise errors.Invalid("no picture has that name")
        return File("picture.png", "image/png", data)

    def glass(self, iris: str, wide: int = 0, data: str = "", seen: str = "") -> dict[str, Any]:
        """The device's answer to «look»; without data, it has nothing it may show now."""
        try:
            picture = png(base64.b64decode(data, validate=True), wide) if data else None
        except ValueError:
            picture = None
        if data and picture is None:
            raise errors.Invalid("it is no picture of the glass")
        self.devices.pictured(self.devices.of(iris), picture, seen)
        return {}

    def table(self) -> dict[str, Callable[..., Any]]:
        return {"view.get": self.get, "view.act": self.act, "view.sure": self.sure, "image.get": self.image, "glass.put": self.glass}

    # ---- the faces ---------------------------------------------------------------------------------------------------

    def _carry(self, device: Device, do: str, value: str, language: str, sure: bool = False) -> None:
        if device.shown:
            device.touched, device.shown = {"do": do, "value": value}, None
            return  # it was the AI's to hear; what was under it is there again
        if do in (home.HOME, home.LIST):
            device.face = "" if do == home.HOME else home.LIST
            self.screens.home(device)
        elif device.whole and do == BACK and self.where(device):
            device.face = home.LIST  # what was under the face is there again
        elif device.whole and do.startswith(OPEN) and not self.where(device):
            device.face = do[len(OPEN):]
        elif device.whole and not self.where(device):
            self.screens.act(device, do, value, language, self.door.requester(), sure)
        elif do.startswith(home.FACE):
            device.face = do[len(home.FACE):]
        elif not do.startswith("@"):
            face = self.where(device)
            if not face:
                return
            try:
                self.face_door.act(face, {"do": do, "value": value, "language": language}, timeout=ACT_TIMEOUT)
            except errors.CallError as err:
                self.log.warning(f"the face of {face} refused «{do[:40]}»: {type(err).__name__}")

    def where(self, device: Device) -> str:
        """The plugin whose face is on; "" is Iris's own home. One that was taken out meanwhile is left; one that only
        starts again is waited for."""
        there = self.face_door.listed()
        if device.face and device.face != home.LIST and device.face not in there:
            device.face = ""
        first = device.settings["home"]
        return "" if device.face == home.LIST else device.face or (first if first in there and device.new else "")

    def faces(self, language: str) -> list[tuple[str, str, str]]:
        """Every face but this plugin's own, by its title."""
        found = []
        for one in self.face_door.describe_all(timeout=DESCRIBE_TIMEOUT):
            if one["plugin"] == self.face_door.me:
                continue
            said = one["result"] if one["ok"] and isinstance(one["result"], dict) else {}
            found.append((one["plugin"], words(said.get("title"), language) or one["plugin"],
                          words(said.get("note"), language) or ""))
        return sorted(found, key=lambda face: face[1].casefold())

    def draw(self, device: Device, language: str, requester: Any = None) -> tuple[dict[str, Any], float | None]:
        language = language if language in LANGUAGES else "es"
        if device.shown and device.shown[1] <= time.monotonic():
            device.shown = None
        if device.shown:
            return device.shown[0], None
        face = self.where(device)
        if not face and device.whole:
            view, refresh, problems = clean(self.screens.draw(device, language, requester), language, own=True, keep=self.devices.keep_picture)
            for problem in problems:
                self.log.debug(f"a page of Iris: {problem}")
            if "back" not in view and device.settings["home"]:
                view["back"] = home.HOME
            return view, refresh
        if not face:
            view, refresh, _ = clean(home.view(self.now(), self.faces(language), language), language, own=True)
            if device.face == home.LIST:
                view["back"] = home.HOME
            return view, refresh
        try:
            view, refresh, _ = self.ask(face, language)
        except errors.CallError:
            view, refresh = {"pieces": [{"type": "text", "tone": "soft", "text": {
                "es": "Esta cara no contesta", "en": "This face does not answer"}[language]}], "title": face}, AGAIN
        if "canvas" in view and not device.new:
            view = {"title": view.get("title") or face, "pieces": [{"type": "text", "tone": "soft", "text": {
                "es": "Esta cara necesita el Iris nuevo", "en": "This face needs the new Iris"}[language]}]}
        # From the face Iris starts on, back is the list of all of them.
        view.setdefault("back", BACK if device.whole and device.face else home.HOME if device.face else home.LIST)
        return view, refresh

    def ask(self, face: str, language: str) -> tuple[dict[str, Any], float | None, list[str]]:
        """A face's view, cleaned, under the title it describes itself with."""
        said = self.face_door.describe(face, timeout=DESCRIBE_TIMEOUT)
        title = words(said.get("title"), language) if isinstance(said, dict) else None
        answer = self.face_door.get(face, language, timeout=GET_TIMEOUT)
        view, refresh, problems = clean(answer, language, title=title or face, keep=self.devices.keep_picture)
        if not title:
            problems.insert(0, 'describe answers {"title": {"es": ..., "en": ...}}')
        return view, refresh, problems
