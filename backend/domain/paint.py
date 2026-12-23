"""The pictures of Iris's own screens, made here with nothing but the standard library: ECH0's marks and icons in the ink
of the day or of the night (icons.json has their shapes; tools/icons.js draws them), and the background of the panel."""

from __future__ import annotations

import base64
import json
import math
import struct
import zlib
from functools import lru_cache
from pathlib import Path

SIDE = 466
_DRAWN: dict[str, tuple[int, str]] = json.loads((Path(__file__).resolve().parents[1] / "icons.json").read_text(encoding="utf-8"))
_HEAD = b"\x89PNG\r\n\x1a\n"

# The panel's own backdrops (nix-ui): their names, and their colour.
BACKDROPS = {
    "rosa": ("Rosa empolvado", "Dusty rose", "#b9a5a4"), "arena": ("Arena", "Sand", "#bfae94"),
    "salvia": ("Salvia", "Sage", "#9fae9c"), "niebla": ("Niebla azul", "Blue mist", "#9aa8b8"),
    "ciruela": ("Ciruela", "Plum", "#9a7f8c"), "ambar": ("Ámbar apagado", "Muted amber", "#c29a6b"),
    "terracota": ("Terracota", "Terracotta", "#b48573"), "lavanda": ("Lavanda gris", "Grey lavender", "#a6a0b8"),
    "piedra": ("Piedra", "Stone", "#a9a6a0"), "oliva": ("Oliva", "Olive", "#9a9a78"),
    "acero": ("Acero", "Steel", "#8c9aa3"), "cobre": ("Cobre", "Copper", "#a87a5e"),
    "hueso": ("Hueso", "Bone", "#cfc6bb"), "musgo": ("Musgo", "Moss", "#7f8f7a"),
    "mar": ("Mar profundo", "Deep sea", "#6f8a92"), "vino": ("Vino", "Wine", "#8a5f66"),
}
Colour = tuple[float, float, float]


def _part(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def drawn(name: str, size: object) -> bool:
    return f"{name}-{size}" in _DRAWN


@lru_cache(maxsize=512)
def icon(name: str, size: object, ink: str) -> bytes:
    """A picture whose sixteen colours are one, from clear to whole."""
    side, shape = _DRAWN[f"{name}-{size}"]
    return (_HEAD + _part(b"IHDR", struct.pack(">IIBBBBB", side, side, 4, 3, 0, 0, 0)) + _part(b"PLTE", bytes.fromhex(ink[1:]) * 16)
            + _part(b"tRNS", bytes(range(0, 256, 17))) + _part(b"IDAT", base64.b64decode(shape)) + _part(b"IEND", b""))


def _rgb(colour: str) -> Colour:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def _mix(a: Colour, b: Colour, part: float) -> Colour:
    return a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part, a[2] + (b[2] - a[2]) * part


_BLACK, _WHITE, _PALE = (0.0, 0.0, 0.0), (255.0, 255.0, 255.0), _rgb("#f4f1ed")


def base(backdrop: str, day: bool) -> str:
    """The plain colour under everything."""
    tone = _mix(_rgb(BACKDROPS[backdrop][2]), _PALE, .94) if day else _BLACK
    return "#" + "".join(f"{round(n):02x}" for n in tone)


def _between(stops: tuple[tuple[float, ...], ...], at: float) -> tuple[float, ...]:
    """The value at `at` of what goes from stop to stop; the first number of each is where it is."""
    if at <= stops[0][0]:
        return stops[0][1:]
    for before, after in zip(stops, stops[1:]):
        if at <= after[0]:
            part = (at - before[0]) / (after[0] - before[0])
            return tuple(a + (b - a) * part for a, b in zip(before[1:], after[1:]))
    return stops[-1][1:]


PARTS = {"all": (0, SIDE, None), "top": (0, 108, ((0, 1.0), (.13 * SIDE, 1.0), (.23 * SIDE, 0.0))),
         "deep": (0, 130, ((0, 1.0), (.185 * SIDE, 1.0), (.275 * SIDE, 0.0))),
         "foot": (308, SIDE, ((.66 * SIDE, 0.0), (.8 * SIDE, 1.0), (SIDE, 1.0)))}


@lru_cache(maxsize=16)
def ground(backdrop: str, day: bool, part: str = "all") -> bytes:
    """The panel's background, as its own style draws it: a fade from the top, an arch of light and its rim. `top`, `deep`
    and `foot` are the same picture where it lets go: what scrolls goes under them."""
    tone, under = _rgb(BACKDROPS[backdrop][2]), _rgb(base(backdrop, day))
    if day:
        top, arch, fade, rim = _mix(tone, _PALE, .72), _mix(tone, _BLACK, .04), (*_mix(tone, _PALE, .35), .65), (*_WHITE, .55)
    else:
        top, arch, fade, rim = _mix(tone, _BLACK, .66), _mix(tone, _WHITE, .06), (*_mix(tone, _BLACK, .3), .6), (*_mix(tone, _WHITE, .3), .35)
    down = ((0, *top), (.143, *_mix(under, top, .72)), (.325, *_mix(under, top, .42)), (.507, *_mix(under, top, .16)), (.65, *under))
    # Both lights are ovals: what they give goes by the distance to their middle, so it is worked out once per step.
    steps = 400
    arches = [_between(((0, *arch, 1.0), (.45, *fade), (.75, *fade[:3], 0.0)), i / steps) for i in range(steps + 1)]
    rims = [_between(((0, *rim), (.7, *rim[:3], 0.0)), i / steps) for i in range(steps + 1)]
    begin, end, veil = PARTS[part]
    half = [(x + .5) / 1 for x in range(SIDE // 2)]  # both halves are the same
    across_arch, across_rim = [(x / 1174) ** 2 for x in half], [(x / 645.8) ** 2 for x in half]
    depth, before, raw = (4 if veil else 3), b"", bytearray()
    for y in range(begin, end):
        plain = _between(down, (y + .5) / SIDE)
        far_arch, far_rim = ((y + .5 + 79) / 509.5) ** 2, ((y + .5 + 32.8) / 280.2) ** 2
        clear = bytes([round(255 * _between(veil, y + .5)[0])]) if veil else b""
        side = []
        for x in range(SIDE // 2):
            red, green, blue = plain
            for lights, far in ((arches, across_arch[x] + far_arch), (rims, across_rim[x] + far_rim)):
                if far < 1:
                    r, g, b, much = lights[int(math.sqrt(far) * steps)]
                    red, green, blue = red + (r - red) * much, green + (g - green) * much, blue + (b - blue) * much
            side.append(bytes((int(red + .5), int(green + .5), int(blue + .5))) + clear)
        line = b"".join(reversed(side)) + b"".join(side)
        above = before or bytes(len(line))
        raw += b"\x02" + bytes((a - b) & 255 for a, b in zip(line, above))  # each line as what changes from the one above
        before = line
    return (_HEAD + _part(b"IHDR", struct.pack(">IIBBBBB", SIDE, end - begin, 8, 6 if depth == 4 else 2, 0, 0, 0))
            + _part(b"IDAT", zlib.compress(bytes(raw), 9)) + _part(b"IEND", b""))
