"""A view: what Iris draws. Either `pieces`, a closed set that places itself, or a `canvas` (canvas.py), where the face
puts every text, shape and picture. Plain data, so the device needs no new program for a new face.

`clean` turns whatever a face answered into a view the device can draw, and says in words what it had to leave out:
the device trusts it, and whoever makes a face reads the words with the tool `check`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from typing import Any

from .canvas import TALL_MOST, SIDE, Canvas
from .sounds import notes

LANGUAGES = ("es", "en")
SIZES = ("small", "normal", "big", "huge")
TONES = ("ink", "soft", "quiet", "live", "warn")
PIECES_MOST = 30
TEXT_MOST = 600      # one piece of text
LABEL_MOST = 60      # a title, a button, a row
DO_MOST = 120
ALL_TEXT_MOST = 6000  # together
BYTES_MOST = 48_000   # as JSON: the device reads an answer of 64 KB
OWN = "@"            # an action that starts with it is Iris's own, never a face's

# Which keys each piece has, and which of them it needs.
PIECES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "text": (frozenset({"text", "size", "tone"}), frozenset({"text"})),
    "button": (frozenset({"text", "do", "strong"}), frozenset({"text", "do"})),
    "row": (frozenset({"text", "note", "do"}), frozenset({"text"})),
    "ring": (frozenset({"value", "tone"}), frozenset({"value"})),
    "input": (frozenset({"text", "ask", "do"}), frozenset({"text", "do"})),
}
FREE_KEYS = frozenset({"canvas", "background", "tall", "place", "start"})
PLACE_MOST = 23
VIEW_KEYS = frozenset({"title", "back", "busy", "refresh", "pieces", "on", "awake", "wake", "sound"}) | FREE_KEYS
# What the person does with the whole glass, the side buttons or the device itself.
MOMENTS = ("tap", "hold", "left", "right", "up", "down", "upper", "lower", "shake")

# The letters the device has (Inter, Latin). Others would be holes on the glass.
_ODD = {0x131, 0x152, 0x153, 0x2C6, 0x2DA, 0x2DC, 0x2022, 0x2026, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC,
        0x2122, 0x2191, 0x2193, 0x2212}


def _drawn(letter: str) -> bool:
    n = ord(letter)
    return (letter == "\n" or 0x20 <= n <= 0x7E or 0xA1 <= n <= 0xAC or 0xAE <= n <= 0xFF or n in _ODD
            or 0x2013 <= n <= 0x2014 or 0x2018 <= n <= 0x201A or 0x201C <= n <= 0x201E)


def drawable(text: str) -> bool:
    """The glass can show every letter of it."""
    return all(map(_drawn, text))


def words(value: object, language: str) -> str | None:
    """Text as a face gives it: a string, a number, or one per language ({"es", "en"}). None: it is no text."""
    if isinstance(value, Mapping):
        value = value.get(language) or next((value[k] for k in LANGUAGES if value.get(k)), None)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        value = str(value)
    return value if isinstance(value, str) else None


class _Cleaner:
    def __init__(self, language: str) -> None:
        self.language = language
        self.problems: list[str] = []
        self.room = ALL_TEXT_MOST

    def say(self, problem: str) -> None:
        if problem not in self.problems:
            self.problems.append(problem)

    def text(self, value: object, where: str, most: int, lines: bool = False) -> str:
        found = words(value, self.language)
        if found is None:
            self.say(f"{where} is not text")
            return ""
        found = found.replace("\r\n", "\n").replace("\u00a0", " ").replace("\t", " ")
        shown = "".join(c for c in (found if lines else " ".join(found.split())) if _drawn(c)).strip()
        if len(shown) < len(found.strip()) and any(not _drawn(c) for c in found):
            self.say(f"{where} has letters or emoji Iris cannot draw: they are left out")
        most = min(most, max(self.room, 0))
        if len(shown) > most:
            self.say(f"{where} is longer than {most} characters: it is cut")
            shown = shown[:max(most - 1, 0)].rstrip() + ("…" if most else "")
        self.room -= len(shown)
        return shown

    def do(self, value: object, where: str, own: bool) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > DO_MOST or "\n" in value:
            self.say(f"{where}: `do` is a short text of at most {DO_MOST} characters")
            return ""
        if value.startswith(OWN) and not own:
            self.say(f"{where}: a `do` that starts with {OWN} is Iris's own")
            return ""
        return value

    def piece(self, piece: object, where: str, own: bool) -> dict[str, Any] | None:
        kind = piece.get("type") if isinstance(piece, Mapping) else None
        if not isinstance(piece, Mapping) or not isinstance(kind, str) or kind not in PIECES:
            self.say(f"{where}: `type` is one of {', '.join(PIECES)}")
            return None
        known, needed = PIECES[kind]
        for key in piece:
            if key not in known | {"type"}:
                self.say(f"{where} ({kind}) has no `{key}`")
        for key in needed:
            if piece.get(key) is None:
                self.say(f"{where} ({kind}) needs `{key}`")
                return None
        out: dict[str, Any] = {"type": kind}
        if kind == "ring":
            value = piece["value"]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                self.say(f"{where} (ring): `value` is a number from 0 to 100")
                return None
            out["value"] = round(min(max(value, 0), 100))
        else:
            out["text"] = self.text(piece["text"], f"{where} ({kind})", TEXT_MOST if kind == "text" else LABEL_MOST,
                                    kind == "text")
            if not out["text"]:
                return None
        for key, choices in (("size", SIZES), ("tone", TONES)):
            if piece.get(key) is not None and key in known:
                if piece[key] in choices:
                    out[key] = piece[key]
                else:
                    self.say(f"{where} ({kind}): `{key}` is one of {', '.join(choices)}")
        for key in ("note", "ask"):
            if piece.get(key) is not None and key in known:
                out[key] = self.text(piece[key], f"{where} `{key}`", LABEL_MOST)
        if piece.get("do") is not None and "do" in known:
            out["do"] = self.do(piece["do"], where, own)
            if not out["do"]:
                return None
        if piece.get("strong") is True and "strong" in known:
            out["strong"] = True
        return out


def _pieces(c: _Cleaner, given: list[Any], own: bool) -> list[dict[str, Any]]:
    if len(given) > PIECES_MOST:
        c.say(f"a view has at most {PIECES_MOST} pieces: the rest is left out")
    pieces, rings = [], 0
    for i, one in enumerate(given[:PIECES_MOST]):
        made = c.piece(one, f"piece {i + 1}", own)
        if made is None:
            continue
        rings += made["type"] == "ring"
        if made["type"] == "ring" and rings > 1:
            c.say("a view has one ring")
            continue
        pieces.append(made)
    return pieces


def _free(c: _Cleaner, answer: Mapping[str, Any], view: dict[str, Any], own: bool,
          keep: Callable[[str, bytes], None] | None) -> None:
    canvas = Canvas(c, own, keep)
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
    if answer.get("place") is not None:
        if isinstance(answer["place"], str) and 0 < len(answer["place"]) <= PLACE_MOST and answer["place"].isascii():
            view["place"] = answer["place"]
        else:
            c.say(f"`place` is a short name, of at most {PLACE_MOST} plain letters: coming back to it is coming back where one was")
    if answer.get("start") == "end":
        view["start"] = "end"
    elif answer.get("start") is not None:
        c.say('`start` is "end": the view shows its end first, as a conversation does')
    while view["canvas"] and len(json.dumps(view, ensure_ascii=False).encode()) > BYTES_MOST:
        c.say(f"the canvas is over {BYTES_MOST // 1000} KB: its last things are left out")
        del view["canvas"][-max(len(view["canvas"]) // 10, 1):]


def _moments(c: _Cleaner, answer: Mapping[str, Any], view: dict[str, Any], own: bool) -> None:
    on = answer.get("on")
    if isinstance(on, Mapping):
        found = {}
        for key, does in on.items():
            if key not in MOMENTS:
                c.say(f"`on` has no `{key}`: it has {', '.join(MOMENTS)}")
            elif c.do(does, f"`on.{key}`", own):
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


def clean(answer: object, language: str = "es", *, title: str | None = None, own: bool = False,
          keep: Callable[[str, bytes], None] | None = None) -> tuple[dict[str, Any], float | None, list[str]]:
    """The view to draw, the seconds after which it is asked again (None: only when told), and what was wrong.
    `title`: the one Iris puts on every face, which a face cannot change; a canvas draws its own. `own`: it is Iris's
    own home. `keep` is given each picture, which the device asks for by its name."""
    c = _Cleaner(language if language in LANGUAGES else "es")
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
    if answer.get("back") is not None:
        back = c.do(answer["back"], "back", own)
        if back:
            view["back"] = back
    if answer.get("busy") is True:
        view["busy"] = True
    _moments(c, answer, view, own)
    if free:
        _free(c, answer, view, own, keep)
    else:
        view["pieces"] = _pieces(c, answer["pieces"], own)
        for key in FREE_KEYS & set(answer):
            c.say(f"`{key}` goes with a `canvas`")
    refresh = answer.get("refresh")
    if refresh is not None and (isinstance(refresh, bool) or not isinstance(refresh, (int, float)) or refresh <= 0):
        c.say("`refresh` is a number of seconds")
        refresh = None
    return view, None if refresh is None else float(refresh if own else max(refresh, 5)), c.problems


def seal(view: Mapping[str, Any]) -> str:
    """A short name for exactly this view: the device says which one it has."""
    return hashlib.sha256(json.dumps(view, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
