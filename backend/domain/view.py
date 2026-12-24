"""A view: what Iris draws. Either `pieces` (pieces.py), which place themselves, or a `canvas` (canvas.py), where the
face puts every text, shape and picture. Plain data, so the device needs no new program for a new face.

`clean` turns whatever a face answered into a view the device can draw, and says in words what it had to leave out:
the device trusts it, and whoever makes a face reads the words with the tool `check`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from typing import Any

from . import pieces
from .canvas import TALL_MOST, Canvas
from .cleaner import LABEL_MOST, Cleaner
from .glass import SIDE
from .numbers import is_number
from .sounds import notes

BYTES_MOST = 48_000  # as JSON: the device reads an answer of 64 KB
AGAIN_LEAST = 5      # seconds between two questions to a face
PLACE_MOST = 23
FREE_KEYS = frozenset({"canvas", "background", "tall", "place", "start"})
VIEW_KEYS = frozenset({"title", "back", "busy", "refresh", "pieces", "on", "awake", "wake", "sound"}) | FREE_KEYS
# What the person does with the whole glass, the side buttons or the device itself.
MOMENTS = ("tap", "hold", "left", "right", "up", "down", "upper", "lower", "shake")


def _place(c: Cleaner, answer: Mapping[str, Any], view: dict[str, Any]) -> None:
    """Which page this is, and whether it opens at its end."""
    place, start = answer.get("place"), answer.get("start")
    if isinstance(place, str) and 0 < len(place) <= PLACE_MOST and place.isascii():
        view["place"] = place
    elif place is not None:
        c.say(f"`place` is a short name, of at most {PLACE_MOST} plain letters: coming back to it is coming back where one was")
    if start == "end":
        view["start"] = "end"
    elif start is not None:
        c.say('`start` is "end": the view shows its end first, as a conversation does')


def _free(c: Cleaner, answer: Mapping[str, Any], view: dict[str, Any], keep: Callable[[str, bytes], None] | None) -> None:
    canvas = Canvas(c, keep)
    if "pieces" in answer:
        c.say("a view has `pieces` or a `canvas`, not both: the pieces are left out")
    view["canvas"] = canvas.clean(answer["canvas"])
    if answer.get("background") is not None:
        color = canvas.color(answer["background"], "`background`")
        if color:
            view["background"] = color
    tall = canvas.number(answer, "tall", (SIDE, TALL_MOST, SIDE), "the view")
    if tall != SIDE:
        view["tall"] = tall
    _place(c, answer, view)
    while view["canvas"] and len(json.dumps(view, ensure_ascii=False).encode()) > BYTES_MOST:
        c.say(f"the canvas is over {BYTES_MOST // 1000} KB: its last things are left out")
        del view["canvas"][-max(len(view["canvas"]) // 10, 1):]


def _moments(c: Cleaner, answer: Mapping[str, Any], view: dict[str, Any]) -> None:
    on = answer.get("on")
    if isinstance(on, Mapping):
        found = {}
        for key, does in on.items():
            if key not in MOMENTS:
                c.say(f"`on` has no `{key}`: it has {', '.join(MOMENTS)}")
            elif c.do(does, f"`on.{key}`"):
                found[key] = does
        if found:
            view["on"] = found
    elif on is not None:
        c.say("`on` is an object: {\"shake\": \"what to do\"}")
    for key in ("awake", "wake"):
        if answer.get(key) is True:
            view[key] = True
    if answer.get("sound") is not None:
        found = notes(answer["sound"])
        if found:
            view["sound"] = found
        else:
            c.say("`sound` is a name (ding, done, alarm, error) or up to 32 [hertz, milliseconds]")


def _refresh(c: Cleaner, answer: Mapping[str, Any]) -> float | None:
    refresh = answer.get("refresh")
    if refresh is None:
        return None
    if not is_number(refresh) or refresh <= 0:
        c.say("`refresh` is a number of seconds")
        return None
    return float(refresh if c.own else max(refresh, AGAIN_LEAST))


def clean(answer: object, language: str = "es", *, title: str | None = None, own: bool = False,
          keep: Callable[[str, bytes], None] | None = None) -> tuple[dict[str, Any], float | None, list[str]]:
    """The view to draw, the seconds after which it is asked again (None: only when told), and what was wrong.
    `title`: the one Iris puts on every face, which a face cannot change; a canvas draws its own. `own`: it is one of
    Iris's own pages. `keep` is given each picture, which the device asks for by its name."""
    c = Cleaner(language, own)
    free = isinstance(answer, Mapping) and isinstance(answer.get("canvas"), list)
    if not isinstance(answer, Mapping) or not (free or isinstance(answer.get("pieces"), list)):
        return {"pieces": []}, None, ["a view is {\"pieces\": [...]} or {\"canvas\": [...]}"]
    for key in answer:
        if key not in VIEW_KEYS:
            c.say(f"a view has no `{key}`")
    view: dict[str, Any] = {}
    shown = title if title is not None else answer.get("title")
    if shown:
        view["title"] = c.text(shown, "title", LABEL_MOST)
    back = c.do(answer["back"], "back") if answer.get("back") is not None else ""
    if back:
        view["back"] = back
    if answer.get("busy") is True:
        view["busy"] = True
    _moments(c, answer, view)
    if free:
        _free(c, answer, view, keep)
    else:
        view["pieces"] = pieces.clean(c, answer["pieces"])
        for key in sorted(FREE_KEYS & set(answer)):
            c.say(f"`{key}` goes with a `canvas`")
    return view, _refresh(c, answer), c.problems


def seal(view: Mapping[str, Any]) -> str:
    """A short name for exactly this view: the device says which one it has."""
    return hashlib.sha256(json.dumps(view, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
