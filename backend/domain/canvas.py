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

SIDE = 466
THINGS_MOST = 80
MOVES_MOST = 4
POINTS_MOST = 60
TALL_MOST = 4000
PICTURES_MOST = 24
PICTURE_BYTES = 200_000
PICTURES_BYTES = 500_000  # of one view: the device keeps 2 MB
TONES = {"ink": "#f4f3f1", "soft": "#c0beba", "quiet": "#9a9894", "live": "#86cfae", "warn": "#eeb28f",
         "tone": "#292829", "black": "#000000"}
_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,23}$")
_PNG = b"\x89PNG\r\n\x1a\n"
EASES = ("linear", "in", "out", "both")

# number: (least, most, usual); usual None: it is needed.
NUMBERS: dict[str, dict[str, tuple[int, int, int | None]]] = {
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
ASK_MOST = 60
OPACITY = (0, 100, 100)


def picture_size(data: bytes) -> tuple[int, int] | None:
    """Of a PNG, from its first block. None: it is none."""
    if len(data) < 33 or data[:8] != _PNG or data[12:16] != b"IHDR":
        return None
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


class Canvas:
    """`c` is view.py's cleaner: its texts, its actions and its list of problems."""

    def __init__(self, c: Any, own: bool, keep: Callable[[str, bytes], None] | None) -> None:
        self.c, self.own, self.keep = c, own, keep
        self.pictures = 0
        self.picture_bytes = 0

    def number(self, thing: Mapping[str, Any], key: str, bounds: tuple[int, int, int | None], where: str) -> int | None:
        value = thing.get(key)
        if value is None:
            if bounds[2] is None:
                self.c.say(f"{where} needs `{key}`")
            return bounds[2]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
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
        for key, bounds in {**NUMBERS[kind], "opacity": OPACITY}.items():
            value = self.number(thing, key, bounds, where)
            if value is None:
                return None
            if value != bounds[2]:  # the device knows the usual one
                out[key] = value
        for key in COLORS[kind]:
            if thing.get(key) is not None:
                color = self.color(thing[key], f"{where}: `{key}`")
                if color:
                    out[key] = color
        if not getattr(self, f"_{kind}", lambda *_: True)(thing, out, where):
            return None
        for key in ("do", "hold"):
            if thing.get(key) is not None:
                does = self.c.do(thing[key], where, self.own)
                if does:
                    out[key] = does
        if kind in ("slider", "dial") and "do" not in out:
            self.c.say(f"{where} needs `do`: it is told the value, 0 to 100, when the finger leaves it")
            return None
        if thing.get("ask") is not None:
            if "do" not in out or kind in ("slider", "dial"):
                self.c.say(f"{where}: `ask` goes with a `do`: Iris opens its keyboard and tells it what was written")
            else:
                asked = self.c.text(thing["ask"], f"{where} `ask`", ASK_MOST)
                if asked:
                    out["ask"] = asked
        for key in ("sure", "fixed"):
            if thing.get(key) is True:
                out[key] = True
        if thing.get("id") is not None:
            if isinstance(thing["id"], str) and _ID.match(thing["id"]):
                out["id"] = thing["id"]
            else:
                self.c.say(f"{where}: `id` is a short word of letters and digits")
        glide = self.number(thing, "glide", (0, 5000, 0), where)
        if glide:
            if "id" not in out:
                self.c.say(f"{where}: `glide` needs an `id`, to know it from one view to the next")
            else:
                out["glide"] = glide
        moves = self.moves(thing.get("move"), kind, where)
        if moves:
            out["move"] = moves
        return out

    def moves(self, given: object, kind: str, where: str) -> list[dict[str, Any]]:
        if given is None:
            return []
        out = []
        for one in (given if isinstance(given, list) else [given])[:MOVES_MOST]:
            what = one.get("what") if isinstance(one, Mapping) else None
            if not isinstance(one, Mapping) or what not in MOVES[kind]:
                self.c.say(f"{where}: a `move` has `what`, one of {', '.join(MOVES[kind])}")
                continue
            bounds = OPACITY if what == "opacity" else NUMBERS[kind][what]
            made: dict[str, Any] = {"what": what}
            to, ms = self.number(one, "to", (*bounds[:2], None), where), self.number(one, "ms", (30, 600_000, None), where)
            if to is None or ms is None:
                continue
            made.update(to=to, ms=ms)
            if one.get("from") is not None:
                made["from"] = self.number(one, "from", (*bounds[:2], 0), where)
            delay = self.number(one, "delay", (0, 600_000, 0), where)
            if delay:
                made["delay"] = delay
            again = one.get("repeat")
            if again is True:
                made["repeat"] = True
            elif again:
                made["repeat"] = self.number(one, "repeat", (1, 1000, 1), where)
            if one.get("back") is True:
                made["back"] = True
            if one.get("ease") is not None:
                if one["ease"] in EASES:
                    made["ease"] = one["ease"]
                else:
                    self.c.say(f"{where}: `ease` is one of {', '.join(EASES)}")
            for key in one:
                if key not in ("what", "from", "to", "ms", "delay", "repeat", "back", "ease"):
                    self.c.say(f"{where}: a `move` has no `{key}`")
            out.append(made)
        return out

    # ---- what only one kind has ----------------------------------------------------------------------------------------

    def _text(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        for key, choices in (("weight", ("light", "regular")), ("align", ("left", "center", "right"))):
            if thing.get(key) is not None:
                if thing[key] in choices:
                    out[key] = thing[key]
                else:
                    self.c.say(f"{where}: `{key}` is one of {', '.join(choices)}")
        count = thing.get("count")
        if count is not None:
            if not isinstance(count, Mapping):
                self.c.say(f'{where}: `count` is {{"from": seconds, "to": seconds}}')
                return False
            ends = [self.number(count, key, (0, 359_999, usual), where) for key, usual in (("from", None), ("to", 0))]
            if None in ends:
                return False
            out["count"] = {"from": ends[0], "to": ends[1]}
            if thing.get("end") is not None:
                out["end"] = self.c.do(thing["end"], where, self.own)
            return True
        if thing.get("text") is None:
            self.c.say(f"{where} needs `text`")
            return False
        out["text"] = self.c.text(thing["text"], where, 600, True)
        return bool(out["text"])

    def _box(self, _thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        if "fill" not in out and "line" not in out and not (_thing.get("do") or _thing.get("hold")):
            self.c.say(f"{where} needs `fill`, or `line` with `thick`, to be seen")
        if "line" in out and "thick" not in out:
            out["thick"] = 2
        return True

    def _arc(self, thing: Mapping[str, Any], out: dict[str, Any], _where: str) -> bool:
        if thing.get("round") is True:
            out["round"] = True
        return True

    def _line(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        points = thing.get("points")
        good = isinstance(points, list) and 2 <= len(points) <= POINTS_MOST and all(
            isinstance(p, (list, tuple)) and len(p) == 2
            and all(isinstance(n, (int, float)) and not isinstance(n, bool) and -SIDE <= n <= TALL_MOST for n in p) for p in points)
        if not good:
            self.c.say(f"{where}: `points` is a list of 2 to {POINTS_MOST} [x, y]")
            return False
        out["points"] = [[round(x), round(y)] for x, y in points]
        return self._arc(thing, out, where)

    def _image(self, thing: Mapping[str, Any], out: dict[str, Any], where: str) -> bool:
        data = thing.get("png")
        try:
            data = bytes(data) if isinstance(data, (bytes, bytearray)) else base64.b64decode(data, validate=True)
        except (TypeError, ValueError, binascii.Error):
            data = b""
        size = picture_size(data)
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
