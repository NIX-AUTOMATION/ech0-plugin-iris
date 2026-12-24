"""The pieces of a view: a closed set that places itself on the glass, one under the other."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .cleaner import LABEL_MOST, TEXT_MOST, Cleaner
from .numbers import bounded, is_number

SIZES = ("small", "normal", "big", "huge")
TONES = ("ink", "soft", "quiet", "live", "warn")
PIECES_MOST = 30

# Which keys each piece has, and which of them it needs.
PIECES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "text": (frozenset({"text", "size", "tone"}), frozenset({"text"})),
    "button": (frozenset({"text", "do", "strong"}), frozenset({"text", "do"})),
    "row": (frozenset({"text", "note", "do"}), frozenset({"text"})),
    "ring": (frozenset({"value", "tone"}), frozenset({"value"})),
    "input": (frozenset({"text", "ask", "do"}), frozenset({"text", "do"})),
}


def _main(c: Cleaner, piece: Mapping[str, Any], kind: str, where: str) -> dict[str, Any] | None:
    """What the piece is for: the value of a ring, the words of any other. None: it has nothing to show."""
    if kind == "ring":
        if is_number(piece["value"]):
            return {"value": round(bounded(piece["value"], 0, 100, 0))}
        c.say(f"{where} (ring): `value` is a number from 0 to 100")
        return None
    text = kind == "text"
    shown = c.text(piece["text"], f"{where} ({kind})", TEXT_MOST if text else LABEL_MOST, text)
    return {"text": shown} if shown else None


def _whole(c: Cleaner, piece: Mapping[str, Any], kind: str, where: str) -> bool:
    """Has it what its kind needs? What it has and its kind does not know is said too."""
    known, needed = PIECES[kind]
    for key in piece:
        if key not in known and key != "type":
            c.say(f"{where} ({kind}) has no `{key}`")
    for key in needed:
        if piece.get(key) is None:
            c.say(f"{where} ({kind}) needs `{key}`")
            return False
    return True


def _piece(c: Cleaner, piece: object, where: str) -> dict[str, Any] | None:
    kind = piece.get("type") if isinstance(piece, Mapping) else None
    if not isinstance(piece, Mapping) or not isinstance(kind, str) or kind not in PIECES:
        c.say(f"{where}: `type` is one of {', '.join(PIECES)}")
        return None
    main = _main(c, piece, kind, where) if _whole(c, piece, kind, where) else None
    if main is None:
        return None
    given = {key: value for key, value in piece.items() if key in PIECES[kind][0] and value is not None}
    out: dict[str, Any] = {"type": kind, **main}
    for key, choices in (("size", SIZES), ("tone", TONES)):
        chosen = c.choice(given, key, choices, f"{where} ({kind})")
        if chosen:
            out[key] = chosen
    for key in ("note", "ask"):
        if key in given:
            out[key] = c.text(given[key], f"{where} `{key}`", LABEL_MOST)
    if "do" in given:
        out["do"] = c.do(given["do"], where)
        if not out["do"]:
            return None
    if given.get("strong") is True:
        out["strong"] = True
    return out


def clean(c: Cleaner, given: list[Any]) -> list[dict[str, Any]]:
    if len(given) > PIECES_MOST:
        c.say(f"a view has at most {PIECES_MOST} pieces: the rest is left out")
    pieces: list[dict[str, Any]] = []
    for i, one in enumerate(given[:PIECES_MOST]):
        made = _piece(c, one, f"piece {i + 1}")
        if made is None:
            continue
        if made["type"] == "ring" and any(before["type"] == "ring" for before in pieces):
            c.say("a view has one ring")
            continue
        pieces.append(made)
    return pieces
