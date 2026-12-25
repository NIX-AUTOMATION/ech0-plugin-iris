"""Numbers from outside (a face, the AI, a file, a touch), read so that nothing strange gets further."""

from __future__ import annotations

from typing import TypeGuard

_MOST = 1e300  # a whole number may be longer than any float can hold


def is_number(value: object) -> TypeGuard[float]:
    """A real one: not a yes or no, not NaN, not endless."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and -_MOST <= value <= _MOST


def bounded(value: object, least: float, most: float, usual: float) -> float:
    """`value` inside its bounds; `usual` when it is no number."""
    return min(max(value, least), most) if is_number(value) else usual


def counted(text: str) -> int:
    """The number written in plain digits; 0 when it is anything else."""
    return int(text) if text.isascii() and text.isdigit() and len(text) <= 9 else 0
