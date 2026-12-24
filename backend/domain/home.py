"""The simple home of Iris, for a device whose program cannot draw ECH0's own pages: the time, the day, and the faces the
person's plugins give. It is a face like any other."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

SETTINGS = "@settings"  # the device's own page: which ECH0, sign out, another wifi
HOME = "@home"         # where Iris starts: this, or the face the person chose
LIST = "@faces"        # this one always
FACE = "@face:"

DAYS = {"es": ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"),
        "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")}
MONTHS = {"es": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                 "noviembre", "diciembre"),
          "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                 "November", "December")}


def clock(now: datetime, language: str) -> str:
    return now.strftime("%H:%M") if language == "es" else now.strftime("%I:%M").lstrip("0")


def day(now: datetime, language: str) -> str:
    name, month = DAYS[language][now.weekday()], MONTHS[language][now.month - 1]
    return f"{name}, {now.day} de {month}" if language == "es" else f"{name}, {month} {now.day}"


def minute_left(now: datetime) -> float:
    """Seconds until the clock shows another time."""
    return 60 - now.second - now.microsecond / 1e6 + 0.05


def view(now: datetime, faces: Sequence[tuple[str, str, str]], language: str) -> dict[str, Any]:
    """`faces`: (plugin, title, note), as they show. Asked again when the minute ends."""
    pieces: list[dict[str, Any]] = [{"type": "text", "text": clock(now, language), "size": "huge"},
                                    {"type": "text", "text": day(now, language), "size": "small", "tone": "quiet"}]
    for plugin, title, note in faces:
        pieces.append({"type": "row", "text": title, "do": FACE + plugin, **({"note": note} if note else {})})
    if not faces:
        pieces.append({"type": "text", "tone": "soft", "size": "small", "text": {
            "es": "Pídele a tu IA una cara para Iris y sale aquí", "en": "Ask your AI for a face for Iris and it shows here"}})
    pieces.append({"type": "row", "text": {"es": "Ajustes", "en": "Settings"}, "do": SETTINGS})
    return {"pieces": pieces, "refresh": minute_left(now)}
