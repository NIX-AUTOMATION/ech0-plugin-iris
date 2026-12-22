"""A view: what Iris draws. A closed set of pieces in plain data, so the device needs no new program for a new face.

`clean` turns whatever a face answered into a view the device can draw, and says in words what it had to leave out:
the device trusts it, and whoever makes a face reads the words with the tool `check`.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

LANGUAGES = ("es", "en")
SIZES = ("small", "normal", "big", "huge")
TONES = ("ink", "soft", "quiet", "live", "warn")
PIECES_MOST = 30
TEXT_MOST = 600      # one piece of text
LABEL_MOST = 60      # a title, a button, a row
DO_MOST = 120
ALL_TEXT_MOST = 6000  # together: the device reads an answer of 16 KB
OWN = "@"            # an action that starts with it is Iris's own, never a face's

# Which keys each piece has, and which of them it needs.
PIECES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "text": (frozenset({"text", "size", "tone"}), frozenset({"text"})),
    "button": (frozenset({"text", "do", "strong"}), frozenset({"text", "do"})),
    "row": (frozenset({"text", "note", "do"}), frozenset({"text"})),
    "ring": (frozenset({"value", "tone"}), frozenset({"value"})),
    "input": (frozenset({"text", "ask", "do"}), frozenset({"text", "do"})),
}
VIEW_KEYS = frozenset({"title", "back", "busy", "refresh", "pieces"})

# The letters the device has (Inter, Latin). Others would be holes on the glass.
_ODD = {0x131, 0x152, 0x153, 0x2C6, 0x2DA, 0x2DC, 0x2022, 0x2026, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC,
        0x2122, 0x2191, 0x2193, 0x2212}


def _drawn(letter: str) -> bool:
    n = ord(letter)
    return (letter == "\n" or 0x20 <= n <= 0x7E or 0xA1 <= n <= 0xAC or 0xAE <= n <= 0xFF or n in _ODD
            or 0x2013 <= n <= 0x2014 or 0x2018 <= n <= 0x201A or 0x201C <= n <= 0x201E)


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


def clean(answer: object, language: str = "es", *, title: str | None = None, own: bool = False
          ) -> tuple[dict[str, Any], float | None, list[str]]:
    """The view to draw, the seconds after which it is asked again (None: only when told), and what was wrong.
    `title`: the one Iris puts on every face, which a face cannot change. `own`: it is Iris's own home."""
    c = _Cleaner(language if language in LANGUAGES else "es")
    if not isinstance(answer, Mapping) or not isinstance(answer.get("pieces"), list):
        return {"pieces": []}, None, ["a view is {\"pieces\": [...]}"]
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
    given = answer["pieces"]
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
    view["pieces"] = pieces
    refresh = answer.get("refresh")
    if refresh is not None and (isinstance(refresh, bool) or not isinstance(refresh, (int, float)) or refresh <= 0):
        c.say("`refresh` is a number of seconds")
        refresh = None
    return view, None if refresh is None else float(refresh if own else max(refresh, 5)), c.problems


def seal(view: Mapping[str, Any]) -> str:
    """A short name for exactly this view: the device says which one it has."""
    return hashlib.sha256(json.dumps(view, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
