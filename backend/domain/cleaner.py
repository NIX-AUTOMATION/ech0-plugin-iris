"""What a face says, checked word by word: its texts, its actions, and the list of what had to be left out."""

from __future__ import annotations

import re
from collections.abc import Mapping

LANGUAGES = ("es", "en")
LABEL_MOST = 60       # a title, a button, a row, a question
TEXT_MOST = 600       # of one text
DO_MOST = 120
ALL_TEXT_MOST = 6000  # of one view
OWN = "@"             # an action that starts with it is Iris's own, never a face's

# The letters the device has (Inter, Latin). Others would be holes on the glass.
_ODD = {0x131, 0x152, 0x153, 0x2C6, 0x2DA, 0x2DC, 0x2022, 0x2026, 0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC,
        0x2122, 0x2191, 0x2193, 0x2212}

_HALF = re.compile("[\ud800-\udfff]")  # half of a letter: it cannot be sent


def _has(letter: str) -> bool:
    n = ord(letter)
    return (letter == "\n" or 0x20 <= n <= 0x7E or 0xA1 <= n <= 0xAC or 0xAE <= n <= 0xFF or n in _ODD
            or 0x2013 <= n <= 0x2014 or 0x2018 <= n <= 0x201A or 0x201C <= n <= 0x201E)


def drawable(text: str) -> bool:
    """The glass can show every letter of it."""
    return all(map(_has, text))


def words(value: object, language: str) -> str | None:
    """Text as a plugin gives it: a string, a number, or one per language ({"es", "en"}). None: it is no text."""
    if isinstance(value, Mapping):
        value = value.get(language) or next((value[k] for k in LANGUAGES if value.get(k)), None)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        value = str(value)
    return value if isinstance(value, str) else None


class Cleaner:
    """Of one view. `own`: it is one of Iris's own pages, which may name its own actions."""

    def __init__(self, language: str, own: bool = False) -> None:
        self.language = language if language in LANGUAGES else "es"
        self.own = own
        self.problems: list[str] = []
        self.room = ALL_TEXT_MOST

    def say(self, problem: str) -> None:
        if problem not in self.problems:
            self.problems.append(problem)

    def choice(self, given: Mapping[str, object], key: str, choices: tuple[str, ...], where: str) -> str | None:
        """One of `choices`, or None when it is not there or is another thing."""
        if given.get(key) is None:
            return None
        if given[key] in choices:
            return str(given[key])
        self.say(f"{where}: `{key}` is one of {', '.join(choices)}")
        return None

    def text(self, value: object, where: str, most: int, lines: bool = False) -> str:
        found = words(value, self.language)
        if found is None:
            self.say(f"{where} is not text")
            return ""
        found = found.replace("\r\n", "\n").replace("\u00a0", " ").replace("\t", " ")
        shown = "".join(c for c in (found if lines else " ".join(found.split())) if _has(c)).strip()
        if len(shown) < len(found.strip()) and not drawable(found):
            self.say(f"{where} has letters or emoji Iris cannot draw: they are left out")
        most = min(most, max(self.room, 0))
        if len(shown) > most:
            self.say(f"{where} is longer than {most} characters: it is cut")
            shown = shown[:max(most - 1, 0)].rstrip() + ("…" if most else "")
        self.room -= len(shown)
        return shown

    def do(self, value: object, where: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > DO_MOST or "\n" in value or _HALF.search(value):
            self.say(f"{where}: `do` is a short text of at most {DO_MOST} characters")
            return ""
        if value.startswith(OWN) and not self.own:
            self.say(f"{where}: a `do` that starts with {OWN} is Iris's own")
            return ""
        return value
