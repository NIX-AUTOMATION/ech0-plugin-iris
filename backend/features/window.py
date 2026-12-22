"""`nix.iris@1`: what Iris shows now, and what a touch does. The device keeps nothing: where the person is lives here.

`view.get` waits until there is something new to draw, so a change in a plugin reaches the glass at once. `view.act`
answers with what to draw after the touch; the same `turn` twice (the answer was lost on the way) acts once.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from ech0_plugin import errors
from ech0_plugin.platform import contracts

from ..domain import home
from ..domain.view import LANGUAGES, clean, seal, words

IRIS, FACES, VERSION = "nix.iris", "nix.faces", 1
FOLDER = Path(__file__).resolve().parents[2]
WAIT_MOST = 25.0
ACT_TIMEOUT = 20.0
GET_TIMEOUT = 8.0
DESCRIBE_TIMEOUT = 3.0
AGAIN = 5.0          # seconds before a face that failed is asked again
DEVICES_MOST = 16


class _Device:
    def __init__(self) -> None:
        self.face = ""      # the plugin whose face is on; "" is the home
        self.turn = ""      # the last touch that was carried


class Window:
    def __init__(self, ctx: Any, now: Callable[[], datetime] = datetime.now) -> None:
        self.ctx = ctx
        self.now = now
        self.changed = threading.Condition()
        self.version = 0
        self.over = False
        self.devices: OrderedDict[str, _Device] = OrderedDict()

    def tell(self, *_: Any) -> None:
        """Something may look different: every device that waits looks again."""
        with self.changed:
            self.version += 1
            self.changed.notify_all()

    def stop(self) -> None:
        self.over = True
        self.tell()

    def _device(self, iris: str) -> _Device:
        with self.changed:
            found = self.devices.setdefault(iris, _Device())
            self.devices.move_to_end(iris)
            while len(self.devices) > DEVICES_MOST:
                self.devices.popitem(last=False)
            return found

    # ---- the contract ------------------------------------------------------------------------------------------------

    def get(self, iris: str, language: str = "es", seen: str = "", wait: float = 0) -> dict[str, Any]:
        device, until = self._device(iris), time.monotonic() + min(max(float(wait), 0), WAIT_MOST)
        while True:
            version = self.version
            view, refresh = self.draw(device, language)
            tag = seal(view)
            if tag != seen:
                return {"seen": tag, "view": view}
            left = until - time.monotonic()
            if left <= 0 or self.over:
                return {"seen": tag}
            with self.changed:
                if self.version == version:
                    self.changed.wait(left if refresh is None else min(left, refresh))

    def act(self, iris: str, do: str, language: str = "es", value: str = "", turn: str = "") -> dict[str, Any]:
        device = self._device(iris)
        if not turn or turn != device.turn:
            device.turn = turn
            try:
                self._carry(device, do, value, language)
            finally:
                self.tell()
        view, _ = self.draw(device, language)
        return {"seen": seal(view), "view": view}

    def table(self) -> dict[str, Callable[..., Any]]:
        described = contracts.load(FOLDER, IRIS, VERSION)

        def checked(operation: str, does: Callable[..., Any]) -> Callable[..., Any]:
            return lambda **given: does(**contracts.check_arguments(described, operation, given))

        return {"view.get": checked("view.get", self.get), "view.act": checked("view.act", self.act)}

    # ---- the faces ---------------------------------------------------------------------------------------------------

    def _carry(self, device: _Device, do: str, value: str, language: str) -> None:
        if do == home.HOME:
            device.face = ""
        elif do.startswith(home.FACE):
            device.face = do[len(home.FACE):]
        elif device.face and not do.startswith("@"):
            try:
                self.ctx.call(FACES, VERSION, "act", {"do": do, "value": value, "language": language},
                              plugin=device.face, timeout=ACT_TIMEOUT)
            except errors.CallError as err:
                self.ctx.log.warning(f"the face of {device.face} refused «{do[:40]}»: {type(err).__name__}")

    def faces(self, language: str) -> list[tuple[str, str, str]]:
        """Every face but this plugin's own, by its title."""
        found = []
        for one in self.ctx.call_all(FACES, VERSION, "describe", {}, timeout=DESCRIBE_TIMEOUT):
            if one["plugin"] == self.ctx.name:
                continue
            said = one["result"] if one["ok"] and isinstance(one["result"], dict) else {}
            found.append((one["plugin"], words(said.get("title"), language) or one["plugin"],
                          words(said.get("note"), language) or ""))
        return sorted(found, key=lambda face: face[1].casefold())

    def draw(self, device: _Device, language: str) -> tuple[dict[str, Any], float | None]:
        language = language if language in LANGUAGES else "es"
        face = device.face
        if face and face not in self.ctx.listed(FACES, VERSION):
            face = device.face = ""   # it was taken out meanwhile; one that only starts again is waited for
        if not face:
            view, refresh, _ = clean(home.view(self.now(), self.faces(language), language), language, own=True)
            return view, refresh
        try:
            view, refresh, _ = self.ask(face, language)
        except errors.CallError:
            view, refresh = {"pieces": [{"type": "text", "tone": "soft", "text": {
                "es": "Esta cara no contesta", "en": "This face does not answer"}[language]}], "title": face}, AGAIN
        view.setdefault("back", home.HOME)
        return view, refresh

    def ask(self, face: str, language: str) -> tuple[dict[str, Any], float | None, list[str]]:
        """A face's view, cleaned, under the title it describes itself with."""
        said = self.ctx.call(FACES, VERSION, "describe", {}, plugin=face, timeout=DESCRIBE_TIMEOUT)
        title = words(said.get("title"), language) if isinstance(said, dict) else None
        answer = self.ctx.call(FACES, VERSION, "get", {"language": language}, plugin=face, timeout=GET_TIMEOUT)
        view, refresh, problems = clean(answer, language, title=title or face)
        if not title:
            problems.insert(0, 'describe answers {"title": {"es": ..., "en": ...}}')
        return view, refresh, problems
