"""How much room words take on the glass, as the device breaks them: letters.json has how wide each letter of Inter is
(tools/letters.py writes it)."""

from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from pathlib import Path

_WIDE: dict[str, int] = json.loads((Path(__file__).resolve().parents[1] / "letters.json").read_text(encoding="utf-8"))
_PARTS = re.compile(r"[^ ,.;:\-_)\]}]*[ ,.;:\-_)\]}]*")  # after these the device may start another line


def high(size: int) -> int:
    """Of one line."""
    return size * 2478 // 2048


def wide(words: str, size: int, space: int = 0) -> int:
    return math.ceil(sum(_WIDE.get(letter, 600) for letter in words) * size / 1000) + space * len(words)


@lru_cache(maxsize=2048)
def lines(words: str, size: int, room: int) -> int:
    """How many lines the words take in `room`."""
    count = 0
    for paragraph in words.split("\n"):
        count, used = count + 1, 0
        for part in _PARTS.findall(paragraph):
            whole, bare = wide(part, size), wide(part.rstrip(), size)
            if used and used + bare > room:
                count, used = count + 1, 0
            if bare > room:  # one long word is cut where the line ends
                count += (bare - 1) // room
                whole = whole % room
            used += whole
    return count


def parts(text: str, most: int = 560) -> list[str]:
    """The words in texts a canvas can hold (600 letters each), cut where a line or a sentence ends."""
    out: list[str] = []
    while len(text) > most:
        cut = max(text.rfind("\n", 0, most), text.rfind(". ", 0, most) + 1)
        cut = cut if cut > most // 3 else max(text.rfind(" ", 0, most), most // 2)
        out.append(text[:cut].strip())
        text = text[cut:].strip()
    return [one for one in [*out, text] if one]


def bare(text: str) -> str:
    """An answer's words without the signs it is written with (Markdown)."""
    text = re.sub(r"```[a-zA-Z0-9]*\n?", "", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*\*|__|`)", "", text)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", text)
    text = re.sub(r"(?m)^(\s*)[*+-]\s+", r"\1• ", text)
    text = re.sub(r"(?m)^\s*\|?[\s:|-]{5,}\|?\s*$\n?", "", text)
    text = re.sub(r"(?m)^\s*\|(.*)\|\s*$", lambda row: " · ".join(cell.strip() for cell in row[1].split("|")), text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
