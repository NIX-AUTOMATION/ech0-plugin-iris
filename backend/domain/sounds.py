"""Sounds for Iris's small speaker: notes, each a pitch and how long it lasts. A pitch of 0 is silence."""

from __future__ import annotations

NOTES_MOST = 32
LONGEST = 2000
NAMED: dict[str, list[list[int]]] = {
    "ding": [[1175, 90], [1568, 220]],
    "done": [[784, 110], [988, 110], [1319, 260]],
    "alarm": [[988, 160], [0, 80], [988, 160], [0, 80], [988, 160], [0, 400]] * 3,
    "error": [[392, 160], [0, 40], [294, 320]],
}


def notes(given: object) -> list[list[int]] | None:
    """What the device plays; None: it is no sound."""
    if isinstance(given, str):
        return NAMED.get(given)
    if not isinstance(given, list) or not 1 <= len(given) <= NOTES_MOST:
        return None
    out = []
    for note in given:
        if (not isinstance(note, (list, tuple)) or len(note) != 2
                or any(isinstance(n, bool) or not isinstance(n, (int, float)) for n in note)):
            return None
        hertz, ms = round(note[0]), round(note[1])
        if (hertz and not 60 <= hertz <= 6000) or not 10 <= ms <= LONGEST:
            return None
        out.append([hertz, ms])
    return out
