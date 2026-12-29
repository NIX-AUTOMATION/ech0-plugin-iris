"""The AI's tools: how a face is made and what Iris makes of it, and the device itself: see its glass, put something on
it, ask on it, and change how it behaves."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from collections.abc import Callable
from typing import Any, Protocol

from ech0_plugin import errors

from ...domain.device import DOES, WAYS
from ...domain.sounds import NAMED
from ...domain.view import clean
from ...ports import Device, Devices, Faces

GUIDE = Path(__file__).resolve().parents[2] / "guide.txt"
LINE = ("Iris is the person's round touch screen, and all of it answers to you: `iris__show` puts anything on its glass now "
        "(and can wait for the answer), `iris__look` shows you the glass, `iris__control` changes its light, sound, buttons "
        "and settings. To leave something on it for good, make a plugin that gives it a face (nix.faces@1): read "
        "`iris__guide` first, and look at the result with `iris__check` and `iris__look`.")
LOOK_S = 12.0
WAIT_MOST = 40


class Window(Protocol):
    """What the tools need of the device's window (features/window's Window, handed in by setup)."""

    def ask(self, face: str, language: str) -> tuple[dict[str, Any], float | None, list[str]]: ...


Tool = tuple[str, str, dict[str, Any], Callable[[dict[str, Any]], Any], bool]
"""(name, description, input schema, handler, read only): setup adds each with `ctx.add_tool`."""


def tools(faces: Faces, window: Window, devices: Devices, ask: Callable[..., None]) -> list[Tool]:
    """The AI's tools over the faces, the window and the devices; `ask` is features/asking's Asking.ask."""
    def guide(_arguments: dict[str, Any]) -> str:
        return GUIDE.read_text(encoding="utf-8")

    def check(arguments: dict[str, Any]) -> str:
        face = str(arguments.get("face") or "")
        there = [name for name in faces.providers() if name != faces.me]
        if face not in there:
            return f"No plugin that runs now gives a face called {face!r}. These do: {', '.join(there) or 'none'}."
        language = "en" if arguments.get("language") == "en" else "es"
        try:
            view, refresh, problems = window.ask(face, language)
        except errors.CallError as err:
            return f"The face of {face} does not answer: {err}"
        return json.dumps({"iris_shows": view, "asked_again_after_seconds": refresh, "problems": problems},
                          ensure_ascii=False, indent=1)

    def device() -> Device | str:
        one = devices.find()
        if one is None:
            return "No Iris has come into this ECH0 yet."
        if not one.new:
            return "The person's Iris has an old program: it cannot do this until it gets the new one."
        if not one.here:
            return ("Iris is not listening now: its screen is dark or it is off. The person can wake it with a touch, or "
                    "let it listen in the dark (ECH0 › Nodes › Iris).")
        return one

    def show(arguments: dict[str, Any]) -> str:
        one = device()
        if isinstance(one, str):
            return one
        view, _, problems = clean(arguments.get("view"), one.language, keep=devices.keep_picture)
        if not view.get("pieces") and not view.get("canvas"):
            return json.dumps({"shown": False, "problems": problems}, ensure_ascii=False)
        view.setdefault("back", "@home")
        view["wake"] = True
        if not any(one.get("do") or one.get("hold") for one in (view.get("canvas") or view["pieces"])):
            view["on"] = {"tap": "@home", **view.get("on", {})}  # nothing on it to touch: a touch anywhere takes it away
        wait = min(max(float(arguments.get("wait") or 0), 0), WAIT_MOST)
        devices.show(one, view, max(min(float(arguments.get("seconds") or 60), 3600), wait))
        answer: dict[str, Any] = {"shown": True, "problems": problems}
        if wait:
            touched = devices.wait_for(lambda: one.touched, wait)
            answer["touched"] = {"do": "back"} if touched and touched["do"].startswith("@") else touched
        return json.dumps(answer, ensure_ascii=False)

    def look(_arguments: dict[str, Any]) -> Any:
        one = device()
        if isinstance(one, str):
            return one
        turn = one.glass_turn
        devices.look(one)
        if not devices.wait_for(lambda: one.glass_turn != turn, LOOK_S) or not one.glass:
            return "Iris did not send its picture: it is on a page of its own (a keyboard, the wifi) or the wifi is weak."
        return [{"type": "image", "mimeType": "image/png", "data": base64.b64encode(one.glass).decode("ascii")}]

    def control(arguments: dict[str, Any]) -> str:
        one = devices.find()
        if one is None:
            return "No Iris has come into this ECH0 yet."
        wanted = {key: arguments[key] for key in ("light", "dark_after", "volume", "language", "reach", "home") if key in arguments}
        if wanted.get("home") and wanted["home"] not in faces.providers():
            return f"No plugin gives a face called {wanted['home']!r}."
        if wanted:
            devices.set(one, wanted)
        does = arguments.get("do")
        if does:
            there = device()
            if isinstance(there, str):
                return there
            try:
                ask(there, does, int(arguments.get("x", 233)), int(arguments.get("y", 233)),
                    arguments.get("way", "left"), arguments.get("sound", "ding"))
            except errors.CallError as err:
                return str(err)
        return json.dumps({"listening": one.here, "settings": one.settings, "device": one.said,
                           "newer_program": devices.newer(one) or None}, ensure_ascii=False)

    closed = {"type": "object", "additionalProperties": False}
    return [
        ("guide", "Everything Iris (the person's round touch screen) can draw and tell: read it before you make a face "
         "or show something.", {**closed, "properties": {}}, guide, True),
        ("check", "What Iris shows for the face of a plugin, and what is wrong with it. It touches nothing.",
         {**closed, "required": ["face"], "properties": {
             "face": {"type": "string", "description": "The plugin's name"},
             "language": {"type": "string", "enum": ["es", "en"]}}}, check, True),
        ("look", "A picture of what Iris shows on its glass right now.", {**closed, "properties": {}}, look, True),
        ("show", "Puts a view on Iris now, over what it shows, without making a plugin: a message, a picture, a question. "
         "It goes away when it is touched or its time ends. With `wait` it answers what the person touched.",
         {**closed, "required": ["view"], "properties": {
             "view": {"type": "object", "description": "A view as `guide` says: {\"canvas\": [...]} or {\"pieces\": [...]}"},
             "seconds": {"type": "number", "description": "How long it stays (60 by default, up to 3600)"},
             "wait": {"type": "number", "description": f"Seconds to wait for a touch, up to {WAIT_MOST}"}}}, show, False),
        ("control", "Iris itself: with no arguments it tells how it is (battery, wifi, program, settings). It changes its "
         "light (5-100), the seconds until it goes dark (0: never), its volume (0-100), its language, whether it listens "
         "in the dark, and the face it starts on; and `do` asks one thing of it.",
         {**closed, "properties": {
             "light": {"type": "integer"}, "dark_after": {"type": "integer"}, "volume": {"type": "integer"},
             "language": {"type": "string", "enum": ["own", "es", "en"], "description": "own: the one chosen on the device"},
             "reach": {"type": "boolean", "description": "Listens with the screen dark, also on battery"},
             "home": {"type": "string", "description": "The plugin whose face it starts on; \"\" is its own home"},
             "do": {"type": "string", "enum": ["home", *DOES], "description": "lit and dark turn the screen on and off; "
                    "tap, slide, lower and upper are a finger and the side buttons"},
             "x": {"type": "integer"}, "y": {"type": "integer"}, "way": {"type": "string", "enum": list(WAYS)},
             "sound": {"type": "string", "enum": list(NAMED)}}}, control, False),
    ]
