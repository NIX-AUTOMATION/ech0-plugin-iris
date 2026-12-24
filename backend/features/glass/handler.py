"""`nix.iris@1`, the device's side: what Iris shows now, what a touch does, its pictures and its glass. The device keeps
nothing: where the person is lives here.

`view.get` waits until there is something new, so a change in a plugin, a setting or an order reaches the device at
once. `view.act` answers with what to draw after the touch; the same `turn` twice (the answer was lost) acts once.

`view.sure` is a touch the device swears was a finger on its glass (the AI can touch Iris too: `iris__control`). Only such
a touch, and only on Iris's own pages (the feature screens), carries the person's click on to the rest of ECH0; a face of
another plugin never gets it.
"""

from __future__ import annotations

import base64
import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

from ech0_plugin import File, errors

from ...domain import home
from ...domain.cleaner import LANGUAGES
from ...domain.device import Device
from ...domain.glass import picture
from ...domain.settings import carried
from ...domain.view import clean, seal
from ...ports import Devices, Faces, Log, Pages

WAIT_MOST = 25.0
AGAIN = 5.0          # seconds before a face that failed is asked again
CALLED = 3.0         # seconds between looks at whether a notice came, while nothing else happens
BACK, OPEN = "@back", "go:face:"


class Glass:
    """`requester` says who asks the operation that runs now; `now` is the clock on the wall."""

    def __init__(self, devices: Devices, faces: Faces, pages: Pages, log: Log, requester: Callable[[], Any],
                 now: Callable[[], datetime]) -> None:
        self.devices, self.faces, self.pages, self.log, self.requester, self.now = devices, faces, pages, log, requester, now

    def changed(self, payload: Any, plugin: str | None) -> None:
        """`FaceChanged`: the face of `plugin` looks different. With {"show": true} it is put on the glass."""
        if isinstance(payload, dict) and payload.get("show") is True and plugin in self.faces.listed():
            for device in self.devices.everyone():
                device.face, device.shown = plugin, None
        self.devices.tell()

    # ---- the contract ------------------------------------------------------------------------------------------------

    def get(self, iris: str, language: str = "es", seen: str = "", wait: float = 0, kept: str = "",
            device: dict[str, Any] | None = None) -> dict[str, Any]:
        one, until = self.devices.of(iris), time.monotonic() + min(max(float(wait), 0), WAIT_MOST)
        if device is None:
            one.said = {}  # an old program, which says nothing of itself
        one.language = language
        self.devices.heard(one, device)
        question = self.devices.asks(one)
        try:
            while True:
                version = self.devices.version
                view, refresh = self.draw(one, language)
                if question != one.question:
                    return {"seen": seen or seal(view)}
                answer, news = self._answer(one, view, seen, kept)
                left = until - time.monotonic()
                if news or left <= 0 or self.devices.over:
                    return answer
                self._wait(one, question, version, left if refresh is None else min(left, refresh))
        finally:
            self.devices.answered(one, question)

    def _wait(self, one: Device, question: int, version: int, seconds: float) -> None:
        """Until something changed, or it is time to draw again."""
        showing = self.devices.showing(one)
        if showing:
            seconds = min(seconds, showing[1] + 0.02)
        own = one.whole and not showing and not self.where(one)
        until = time.monotonic() + seconds
        while (left := until - time.monotonic()) > 0:
            if self.devices.moved(one, question, version, min(left, CALLED) if own else left) or (own and self.pages.called(one)):
                return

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
        if self.devices.first_time(one, turn):
            try:
                self._carry(one, do, value, language, sure)
            finally:
                self.devices.tell()
        view, _ = self.draw(one, language, self.requester())
        found = {"seen": seal(view), "view": view}
        if one.new:
            self.devices.drew(one, found["seen"])
        return found

    def image(self, iris: str, name: str) -> Any:
        data = self.devices.picture(name)
        if data is None:
            raise errors.Invalid("no picture has that name")
        return File("picture.png", "image/png", data)

    def put(self, iris: str, wide: int = 0, data: str = "", seen: str = "") -> dict[str, Any]:
        """The device's answer to `look`; without data, it has nothing it may show now."""
        try:
            made = picture(base64.b64decode(data, validate=True), wide) if data else None
        except ValueError:
            made = None
        if data and made is None:
            raise errors.Invalid("it is no picture of the glass")
        self.devices.pictured(self.devices.of(iris), made, seen)
        return {}

    def table(self) -> dict[str, Callable[..., Any]]:
        return {"view.get": self.get, "view.act": self.act, "view.sure": self.sure, "image.get": self.image, "glass.put": self.put}

    # ---- where the person is -------------------------------------------------------------------------------------------

    def where(self, device: Device) -> str:
        """The plugin whose face is on; "" is Iris's own home. One that was taken out meanwhile is left; one that only
        starts again is waited for."""
        there, face = self.faces.listed(), device.face
        if face == home.LIST:
            return ""
        if face and face in there:
            return face
        device.face = ""
        first = device.settings["home"]
        return first if first in there and device.new else ""

    def home(self, device: Device) -> None:
        """Back to where Iris starts, whatever is on."""
        device.face, device.shown = "", None
        self.pages.home(device)

    def _carry(self, device: Device, do: str, value: str, language: str, sure: bool) -> None:
        if self.devices.touched(device, do, value):
            return
        face = self.where(device)
        if do in (home.HOME, home.LIST):
            device.face = "" if do == home.HOME else home.LIST
            self.pages.home(device)
        elif device.whole and face and do == BACK:
            device.face = home.LIST  # what was under the face is there again
        elif device.whole and not face:
            if do.startswith(OPEN):
                device.face = do[len(OPEN):]
            else:
                self.pages.act(device, do, value, language, self.requester(), sure)
        elif do.startswith(home.FACE):
            device.face = do[len(home.FACE):]
        elif face and not do.startswith("@"):
            try:
                self.faces.act(face, do, value, language)
            except errors.CallError as err:
                self.log.warning(f"the face of {face} refused {do[:40]!r}: {type(err).__name__}")

    # ---- what there is to see ------------------------------------------------------------------------------------------

    def draw(self, device: Device, language: str, requester: Any = None) -> tuple[dict[str, Any], float | None]:
        """The view, and the seconds after which it is drawn again (None: only when something changes)."""
        language = language if language in LANGUAGES else "es"
        showing = self.devices.showing(device)
        if showing:
            return showing[0], None
        face = self.where(device)
        if face:
            return self._faced(device, face, language)
        if device.whole:
            view, refresh, problems = clean(self.pages.draw(device, language, requester), language, own=True, keep=self.devices.keep_picture)
            for problem in problems:
                self.log.debug(f"a page of Iris: {problem}")
            if "back" not in view and device.settings["home"]:
                view["back"] = home.HOME
            return view, refresh
        view, refresh, _ = clean(home.view(self.now(), self.faces.all(language), language), language, own=True)
        if device.face == home.LIST:
            view["back"] = home.HOME
        return view, refresh

    def _faced(self, device: Device, face: str, language: str) -> tuple[dict[str, Any], float | None]:
        try:
            view, refresh, _ = self.face(face, language)
        except errors.CallError:
            view, refresh = self._words(language, "Esta cara no contesta", "This face does not answer"), AGAIN
        if "canvas" in view and not device.new:
            view = {"title": view.get("title") or face, **self._words(language, "Esta cara necesita el programa nuevo de Iris", "This face needs Iris's new program")}
        # From the face Iris starts on, back is the list of all of them.
        view.setdefault("back", BACK if device.whole and device.face else home.HOME if device.face else home.LIST)
        return view, refresh

    @staticmethod
    def _words(language: str, es: str, en: str) -> dict[str, Any]:
        return {"pieces": [{"type": "text", "tone": "soft", "text": en if language == "en" else es}]}

    def face(self, plugin: str, language: str) -> tuple[dict[str, Any], float | None, list[str]]:
        """A face's view, cleaned, under the title it describes itself with; and what is wrong with it."""
        title = self.faces.title(plugin, language)
        view, refresh, problems = clean(self.faces.get(plugin, language), language, title=title or plugin, keep=self.devices.keep_picture)
        if not title:
            problems.insert(0, 'describe answers {"title": {"es": ..., "en": ...}}')
        return view, refresh, problems
