"""A free canvas: texts, shapes, pictures and controls, each where the face puts it. The device draws them as they come.

`Canvas.clean` answers only what the device knows how to draw, with every number inside its bounds, and says in words
what it had to leave out. Points: the glass is 466 x 466 and `x`, `y` is the middle of a thing. Angles start at the
top and go clockwise.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
from collections.abc import Callable, Mapping
from typing import Any

from . import png
from .cleaner import LABEL_MOST, TEXT_MOST, Cleaner
from .glass import SIDE
from .numbers import is_number

THINGS_MOST = 80
MOVES_MOST = 4
POINTS_MOST = 60
TALL_MOST = 4000
PICTURES_MOST = 24
PICTURE_BYTES = 200_000
PICTURES_BYTES = 500_000  # of one view: the device keeps 4 MB
TONES = {"ink": "#f4f3f1", "soft": "#c0beba", "quiet": "#9a9894", "live": "#86cfae", "warn": "#eeb28f",
         "tone": "#292829", "black": "#000000"}
_COLOR = re.compile(r"^#[0-9a-fA-F]{6}\Z")
_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,23}\Z")
EASES = ("linear", "in", "out", "both")

Bounds = tuple[int, int, int | None]  # least, most, usual; usual None: it is needed
NUMBERS: dict[str, dict[str, Bounds]] = {
    "text": {"x": (-SIDE, 2 * SIDE, SIDE // 2), "y": (-SIDE, TALL_MOST, SIDE // 2), "w": (10, SIDE, 0), "size": (12, 220, 28),
             "lines": (1, 40, 0), "space": (0, 20, 0)},
    "box": {"x": (-SIDE, 2 * SIDE, SIDE // 2), "y": (-SIDE, TALL_MOST, SIDE // 2), "w": (1, 2 * SIDE, None),
            "h": (1, TALL_MOST, None), "radius": (0, SIDE, 0), "thick": (0, 100, 0)},
    "arc": {"x": (-SIDE, 2 * SIDE, SIDE // 2), "y": (-SIDE, TALL_MOST, SIDE // 2), "r": (4, SIDE, None),
            "from": (-720, 1080, 0), "to": (-720, 1080, 360), "thick": (1, 200, 8)},
    "line": {"thick": (1, 60, 4)},
    "image": {"x": (-SIDE, 2 * SIDE, SIDE // 2), "y": (-SIDE, TALL_MOST, SIDE // 2), "turn": (-3600, 3600, 0),
              "scale": (10, 400, 100)},
    "slider": {"x": (0, SIDE, SIDE // 2), "y": (0, TALL_MOST, SIDE // 2), "w": (6, SIDE, None), "h": (6, SIDE, None),
               "value": (0, 100, None)},
    "dial": {"x": (0, SIDE, SIDE // 2), "y": (0, TALL_MOST, SIDE // 2), "r": (30, SIDE // 2, None),
             "from": (-360, 720, 0), "to": (-360, 720, 360), "thick": (4, 100, 24), "value": (0, 100, None)},
}
COLORS = {"text": ("color",), "box": ("fill", "line"), "arc": ("color",), "line": ("color",), "image": (),
          "slider": ("color", "track"), "dial": ("color", "track")}
MOVES = {"text": ("x", "y", "opacity"), "box": ("x", "y", "w", "h", "opacity"), "arc": ("x", "y", "from", "to", "opacity"),
         "line": ("opacity",), "image": ("x", "y", "turn", "scale", "opacity"), "slider": ("x", "y", "opacity"),
         "dial": ("x", "y", "opacity")}
OTHERS = {"text": ("text", "weight", "align", "count", "end"), "box": (), "arc": ("round",), "line": ("points", "round"),
          "image": ("png",), "slider": (), "dial": ()}
EVERY = ("type", "id", "glide", "do", "hold", "ask", "sure", "fixed", "opacity", "move")
COUNT_MOST = 359_999  # seconds: a hundred hours
WAIT_MOST = 600_000  # milliseconds of a move
MOVE_KEYS = ("what", "from", "to", "ms", "delay", "repeat", "back", "ease")
TOLD_A_VALUE = ("slider", "dial")
OPACITY = (0, 100, 100)


class Canvas:
    """`c` is the view's cleaner: its texts, its actions and its list of problems. `keep` is given each picture."""

    def __init__(self, c: Cleaner, keep: Callable[[str, bytes], None] | None) -> None:
        self.c, self.keep = c, keep
        self.pictures = 0
        self.picture_bytes = 0

    def number(self, thing: Mapping[str, Any], key: str, bounds: Bounds, where: str) -> int | None:
        value = thing.get(key)
        if value is None:
            if bounds[2] is None:
                self.c.say(f"{where} needs `{key}`")
            return bounds[2]
        if not is_number(value):
            self.c.say(f"{where}: `{key}` is a number")
            return bounds[2]
        if not bounds[0] <= value <= bounds[1]:
            self.c.say(f"{where}: `{key}` goes from {bounds[0]} to {bounds[1]}")
        return round(min(max(value, bounds[0]), bounds[1]))

    def color(self, value: object, where: str) -> str | None:
        if isinstance(value, str) and (value in TONES or _COLOR.match(value)):
            return TONES.get(value, value).lower()
        self.c.say(f"{where} is a colour like \"#ff8800\", or one of {', '.join(TONES)}")
        return None

    def clean(self, things: list[Any]) -> list[dict[str, Any]]:
        if len(things) > THINGS_MOST:
            self.c.say(f"a canvas has at most {THINGS_MOST} things: the rest is left out")
        found = (self.thing(one, f"thing {i + 1}") for i, one in enumerate(things[:THINGS_MOST]))
        return [one for one in found if one]

    def thing(self, thing: object, where: str) -> dict[str, Any] | None:
        kind = thing.get("type") if isinstance(thing, Mapping) else None
        if not isinstance(thing, Mapping) or not isinstance(kind, str) or kind not in NUMBERS:
            self.c.say(f"{where}: `type` is one of {', '.join(NUMBERS)}")
            return None
        where = f"{where} ({kind})"
        for key in thing:
            if key not in EVERY and key not in NUMBERS[kind] and key not in COLORS[kind] and key not in OTHERS[kind]:
                self.c.say(f"{where} has no `{key}`")
        out: dict[str, Any] = {"type": kind}
        only_its = {"text": self._text, "box": self._box, "arc": self._round, "line": self._line, "image": self._image}.get(kind)
        if not self._measures(thing, out, where) or (only_its and not only_its(thing, out, where)) or not self._does(thing, out, where):
            return None
        for key in ("sure", "fixed"):
            if thing.get(key) is True:
                out[key] = True
        self._known(thing, out, where)
        moves = self.moves(thing.get("move"), kind, where)
        if moves:
            out["move"] = moves
        return out

    def _measures(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        """Its numbers and its colours. False: one it needs is not there."""
        for key, bounds in {**NUMBERS[out["type"]], "opacity": OPACITY}.items():
            value = self.number(thing, key, bounds, where)
            if value is None:
                return False
            if value != bounds[2]:  # the device knows the usual one
                out[key] = value
        for key in COLORS[out["type"]]:
            color = self.color(thing[key], f"{where}: `{key}`") if thing.get(key) is not None else None
            if color:
                out[key] = color
        return True

    def _does(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        """What a touch of it does. False: it is there only to be touched, and does nothing."""
        for key in ("do", "hold"):
            does = self.c.do(thing[key], where) if thing.get(key) is not None else ""
            if does:
                out[key] = does
        told = out["type"] in TOLD_A_VALUE
        if told and "do" not in out:
            self.c.say(f"{where} needs `do`: it is told the value, 0 to 100, when the finger leaves it")
            return False
        if thing.get("ask") is None:
            return True
        if told or "do" not in out:
            self.c.say(f"{where}: `ask` goes with a `do`: Iris opens its keyboard and tells it what was written")
            return True
        asked = self.c.text(thing["ask"], f"{where} `ask`", LABEL_MOST)
        if asked:
            out["ask"] = asked
        return True

    def _known(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> None:
        """The name it is known by from one view to the next, and how it goes from one to the other."""
        if thing.get("id") is not None:
            if isinstance(thing["id"], str) and _ID.match(thing["id"]):
                out["id"] = thing["id"]
            else:
                self.c.say(f"{where}: `id` is a short word of letters and digits")
        glide = self.number(thing, "glide", (0, 5000, 0), where)
        if glide and "id" in out:
            out["glide"] = glide
        elif glide:
            self.c.say(f"{where}: `glide` needs an `id`, to know it from one view to the next")

    def moves(self, given: object, kind: str, where: str) -> list[dict[str, Any]]:
        if given is None:
            return []
        made = (self._move(one, kind, where) for one in (given if isinstance(given, list) else [given])[:MOVES_MOST])
        return [one for one in made if one]

    def _move(self, one: object, kind: str, where: str) -> dict[str, Any] | None:
        what = one.get("what") if isinstance(one, Mapping) else None
        if not isinstance(one, Mapping) or what not in MOVES[kind]:
            self.c.say(f"{where}: a `move` has `what`, one of {', '.join(MOVES[kind])}")
            return None
        least, most, _ = OPACITY if what == "opacity" else NUMBERS[kind][what]
        to, ms = self.number(one, "to", (least, most, None), where), self.number(one, "ms", (30, WAIT_MOST, None), where)
        if to is None or ms is None:
            return None
        made: dict[str, Any] = {"what": what, "to": to, "ms": ms}
        if one.get("from") is not None:
            made["from"] = self.number(one, "from", (least, most, 0), where)
        delay = self.number(one, "delay", (0, WAIT_MOST, 0), where)
        if delay:
            made["delay"] = delay
        if one.get("repeat"):
            made["repeat"] = one["repeat"] is True or self.number(one, "repeat", (1, 1000, 1), where)
        if one.get("back") is True:
            made["back"] = True
        ease = self.c.choice(one, "ease", EASES, where)
        if ease:
            made["ease"] = ease
        for key in one:
            if key not in MOVE_KEYS:
                self.c.say(f"{where}: a `move` has no `{key}`")
        return made

    # ---- what only one kind has. False: without it there is nothing to draw ---------------------------------------------

    def _text(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        for key, choices in (("weight", ("light", "regular")), ("align", ("left", "center", "right"))):
            chosen = self.c.choice(thing, key, choices, where)
            if chosen:
                out[key] = chosen
        if thing.get("count") is not None:
            return self._count(thing, out, where)
        if thing.get("text") is None:
            self.c.say(f"{where} needs `text`")
            return False
        out["text"] = self.c.text(thing["text"], where, TEXT_MOST, True)
        return bool(out["text"])

    def _count(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        count = thing["count"]
        if not isinstance(count, Mapping):
            self.c.say(f'{where}: `count` is {{"from": seconds, "to": seconds}}')
            return False
        begin, to = self.number(count, "from", (0, COUNT_MOST, None), where), self.number(count, "to", (0, COUNT_MOST, 0), where)
        if begin is None or to is None:
            return False
        out["count"] = {"from": begin, "to": to}
        end = self.c.do(thing["end"], where) if thing.get("end") is not None else ""
        if end:
            out["end"] = end
        return True

    def _box(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        if "fill" not in out and "line" not in out and not (thing.get("do") or thing.get("hold")):
            self.c.say(f"{where} needs `fill`, or `line` with `thick`, to be seen")
        if "line" in out and "thick" not in out:
            out["thick"] = 2
        return True

    def _round(self, thing: Mapping[str, Any], out: dict[str, Any], _where: str) -> bool:
        if thing.get("round") is True:
            out["round"] = True
        return True

    def _line(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        points = thing.get("points")
        good = isinstance(points, list) and 2 <= len(points) <= POINTS_MOST and all(
            isinstance(p, (list, tuple)) and len(p) == 2 and all(is_number(n) and -SIDE <= n <= TALL_MOST for n in p) for p in points)
        if not good:
            self.c.say(f"{where}: `points` is a list of 2 to {POINTS_MOST} [x, y]")
            return False
        out["points"] = [[round(x), round(y)] for x, y in points]
        return self._round(thing, out, where)

    def _image(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        data = thing.get("png")
        try:
            data = bytes(data) if isinstance(data, (bytes, bytearray)) else base64.b64decode(data, validate=True)
        except (TypeError, ValueError, binascii.Error):
            data = b""
        size = png.size_of(data)
        if not size:
            self.c.say(f"{where}: `png` is a PNG picture, in base64")
            return False
        self.pictures += 1
        self.picture_bytes += len(data)
        if max(size) > SIDE or not min(size) or len(data) > PICTURE_BYTES:
            self.c.say(f"{where}: a picture is at most {SIDE} x {SIDE} and {PICTURE_BYTES // 1000} KB; this one is "
                       f"{size[0]} x {size[1]} and {len(data) // 1000} KB")
            return False
        if self.pictures > PICTURES_MOST or self.picture_bytes > PICTURES_BYTES:
            self.c.say(f"a view has at most {PICTURES_MOST} pictures and {PICTURES_BYTES // 1000} KB of them")
            return False
        out["image"] = hashlib.sha256(data).hexdigest()[:16]
        if self.keep:
            self.keep(out["image"], data)
        return True
