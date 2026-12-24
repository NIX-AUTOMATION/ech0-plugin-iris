"""The AI's tools: how a face is made and what Iris makes of it, and the device itself: see its glass, put something on
it, ask on it, and change how it behaves."""

from __future__ import annotations

import base64
import json
from collections.abc import Callable
from typing import Any

from ech0_plugin import errors

from ...domain import home
from ...domain.device import Device
from ...domain.numbers import bounded
from ...domain.settings import USUAL
from ...domain.view import clean
from ...ports import Devices, Faces, Stage
from .schemas import ASKED, CHOICES, SHOW_MOST_S, WAIT_MOST_S

LOOK_S = 12.0
SHOW_S = 60


class Tools:
    """`ask` asks one thing of a device (the panel's own way); `guide` answers the guide to make a face."""

    def __init__(self, devices: Devices, faces: Faces, stage: Stage, ask: Callable[..., None], guide: Callable[[], str]) -> None:
        self.devices, self.faces, self.stage, self.ask, self.read_guide = devices, faces, stage, ask, guide

    def _device(self) -> Device | str:
        """The one that listens, or why there is none."""
        one = self.devices.find()
        if one is None:
            return "No Iris has come into this ECH0 yet."
        if not one.new:
            return "The person's Iris has an old program: it cannot do this until it gets the new one."
        if not self.devices.here(one):
            return ("Iris is not listening now: its screen is dark or it is off. The person can wake it with a touch, or "
                    "turn on Keep listening (ECH0 › Settings › Iris).")
        return one

    def guide(self, _arguments: dict[str, Any]) -> str:
        return self.read_guide()

    def check(self, arguments: dict[str, Any]) -> str:
        face, there = str(arguments.get("face") or ""), self.faces.running()
        if face not in there:
            return f"No plugin that runs now gives a face called {face!r}. These do: {', '.join(there) or 'none'}."
        try:
            view, refresh, problems = self.stage.face(face, "en" if arguments.get("language") == "en" else "es")
        except errors.CallError as err:
            return f"The face of {face} does not answer: {err}"
        return json.dumps({"iris_shows": view, "asked_again_after_seconds": refresh, "problems": problems},
                          ensure_ascii=False, indent=1)

    def show(self, arguments: dict[str, Any]) -> str:
        one = self._device()
        if isinstance(one, str):
            return one
        view, _, problems = clean(arguments.get("view"), one.language, keep=self.devices.keep_picture)
        things = view.get("canvas") or view.get("pieces")
        if not things:
            return json.dumps({"shown": False, "problems": problems}, ensure_ascii=False)
        view.setdefault("back", home.HOME)
        view["wake"] = True
        if not any(thing.get("do") or thing.get("hold") for thing in things):
            view["on"] = {"tap": home.HOME, **view.get("on", {})}  # nothing on it to touch: a touch anywhere takes it away
        wait = bounded(arguments.get("wait"), 0, WAIT_MOST_S, 0)
        stays = bounded(arguments.get("seconds"), 0, SHOW_MOST_S, SHOW_S) or SHOW_S  # no time at all would never be seen
        self.devices.show(one, view, max(stays, wait))
        answer: dict[str, Any] = {"shown": True, "problems": problems}
        if wait:
            touched = self.devices.wait_for(lambda: one.touched, wait)
            answer["touched"] = {"do": "back"} if touched and touched["do"].startswith("@") else touched
        return json.dumps(answer, ensure_ascii=False)

    def look(self, _arguments: dict[str, Any]) -> Any:
        one = self._device()
        if isinstance(one, str):
            return one
        turn = one.glass_turn
        self.devices.look(one)
        if not self.devices.wait_for(lambda: one.glass_turn != turn, LOOK_S) or not one.glass:
            return "Iris did not send its picture: it is on a page of its own (a keyboard, the wifi) or the wifi is weak."
        return [{"type": "image", "mimeType": "image/png", "data": base64.b64encode(one.glass).decode("ascii")}]

    def control(self, arguments: dict[str, Any]) -> str:
        one = self.devices.find()
        if one is None:
            return "No Iris has come into this ECH0 yet."
        for key, choices in CHOICES.items():
            if arguments.get(key) not in (None, *choices):
                return f"`{key}` is one of {', '.join(choices)}."
        wanted = {key: arguments[key] for key in USUAL if key in arguments}
        if wanted.get("home") and wanted["home"] not in self.faces.running():
            return f"No plugin gives a face called {wanted['home']!r}."
        if wanted:
            self.devices.set(one, wanted)
        if arguments.get("do"):
            there = self._device()
            if isinstance(there, str):
                return there
            try:
                self.ask(there, arguments["do"], **{key: arguments[key] for key in ("x", "y", "way", "sound") if arguments.get(key) is not None})
            except errors.CallError as err:
                return str(err)
        return json.dumps({"listening": self.devices.here(one), "settings": one.settings, "device": one.said,
                           "newer_program": self.devices.newer(one) or None}, ensure_ascii=False)

    def table(self) -> list[tuple[str, str, dict[str, Any], Callable[[dict[str, Any]], Any], bool]]:
        """(name, what it is for, what it is asked, what answers, whether it only reads)."""
        return [(name, about, asked, getattr(self, name), reads) for name, about, asked, reads in ASKED]
