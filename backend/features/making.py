"""The two tools with which the person's AI makes a face: how one is written, and what Iris makes of it."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ech0_plugin import errors

from .window import FACES, VERSION, Window

GUIDE = Path(__file__).resolve().parents[1] / "guide.txt"
LINE = ("Iris is the person's round touch screen. To put something on it, make a plugin that gives it a face "
        "(nix.faces@1): read the tool iris__guide first, and look at the result with iris__check.")


def add(ctx: Any, window: Window) -> None:
    def guide(_arguments: dict[str, Any]) -> str:
        return GUIDE.read_text(encoding="utf-8")

    def check(arguments: dict[str, Any]) -> str:
        face = str(arguments.get("face") or "")
        there = [name for name in ctx.providers(FACES, VERSION) if name != ctx.name]
        if face not in there:
            return f"No plugin that runs now gives a face called {face!r}. These do: {', '.join(there) or 'none'}."
        language = "en" if arguments.get("language") == "en" else "es"
        try:
            view, refresh, problems = window.ask(face, language)
        except errors.CallError as err:
            return f"The face of {face} does not answer: {err}"
        return json.dumps({"iris_shows": view, "asked_again_after_seconds": refresh, "problems": problems},
                          ensure_ascii=False, indent=1)

    ctx.add_tool("guide", "How to make a face for Iris, the person's round touch screen: read it before you write one.",
                 {"type": "object", "additionalProperties": False, "properties": {}}, guide, read_only=True)
    ctx.add_tool("check", "What Iris shows for the face of a plugin, and what is wrong with it. It touches nothing.",
                 {"type": "object", "additionalProperties": False, "required": ["face"],
                  "properties": {"face": {"type": "string", "description": "The plugin's name"},
                                 "language": {"type": "string", "enum": ["es", "en"]}}}, check, read_only=True)
    ctx.add_instructions(LINE)
