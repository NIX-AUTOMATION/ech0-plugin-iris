"""What the AI reads of each tool: what it is for and what it is asked."""

from __future__ import annotations

from typing import Any

from ...domain.sounds import NAMED

LINE = ("Iris is the person's round touch screen, and all of it answers to you: `iris__show` puts anything on its glass now "
        "(and can wait for the answer), `iris__look` shows you the glass, `iris__control` changes its light, sound, buttons "
        "and settings. To leave something on it for good, make a plugin that gives it a face (nix.faces@1): read "
        "`iris__guide` first, and look at the result with `iris__check` and `iris__look`.")
WAIT_MOST_S, SHOW_MOST_S = 40, 3600
# What the device does by itself when asked.
DOES = ("lit", "dark", "restart", "tap", "slide", "lower", "upper", "shake", "sound", "look")
CHOICES = {"do": ("home", *DOES), "way": ("left", "right", "up", "down"), "sound": tuple(NAMED), "language": ("own", "es", "en")}


def _asks(required: tuple[str, ...] = (), **properties: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "additionalProperties": False, **({"required": list(required)} if required else {}), "properties": properties}


def _one_of(key: str, about: str = "") -> dict[str, Any]:
    return {"type": "string", "enum": list(CHOICES[key]), **({"description": about} if about else {})}


_WHOLE = {"type": "integer"}
# (name, what it is for, what it is asked, whether it only reads)
ASKED = (
    ("guide", "Everything Iris (the person's round touch screen) can draw and tell: read it before you make a face or show something.",
     _asks(), True),
    ("check", "What Iris shows for the face of a plugin, and what is wrong with it. It touches nothing.",
     _asks(("face",), face={"type": "string", "description": "The plugin's name"}, language={"type": "string", "enum": ["es", "en"]}), True),
    ("look", "A picture of what Iris shows on its glass right now.", _asks(), True),
    ("show", "Puts a view on Iris now, over what it shows, without making a plugin: a message, a picture, a question. "
     "It goes away when it is touched or its time ends. With `wait` it answers what the person touched.",
     _asks(("view",), view={"type": "object", "description": "A view as `guide` says: {\"canvas\": [...]} or {\"pieces\": [...]}"},
           seconds={"type": "number", "description": f"How long it stays (60 by default, up to {SHOW_MOST_S})"},
           wait={"type": "number", "description": f"Seconds to wait for a touch, up to {WAIT_MOST_S}"}), False),
    ("control", "Iris itself: with no arguments it tells how it is (battery, wifi, program, settings). It changes its "
     "light (5-100), the seconds until it goes dark (0: never), its volume (0-100), its language, whether it listens "
     "in the dark, and the face it starts on; and `do` asks one thing of it.",
     _asks(light=_WHOLE, dark_after=_WHOLE, volume=_WHOLE,
           language=_one_of("language", "own: the one chosen on the device"),
           reach={"type": "boolean", "description": "Listens with the screen dark, also on battery"},
           home={"type": "string", "description": "The plugin whose face it starts on; \"\" is its own home"},
           do=_one_of("do", "lit and dark turn the screen on and off; tap, slide, lower and upper are a finger and the side buttons"),
           x=_WHOLE, y=_WHOLE, way=_one_of("way"), sound=_one_of("sound")), False),
)
