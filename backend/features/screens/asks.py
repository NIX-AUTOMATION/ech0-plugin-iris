"""What a package asks for, one line each, as the panel's own confirmation says it."""

from __future__ import annotations

from typing import Any

from .scene import Scene

KINDS = {"network": ("Internet", "Internet"), "folder": ("Carpeta", "Folder"), "credential": ("Credencial", "Credential"),
         "service": ("Servicio en línea", "Online service")}
ACCESS = {"microphone": ("Micrófono", "Microphone"), "camera": ("Cámara", "Camera"), "screen": ("Grabar la pantalla", "Screen recording"),
          "location": ("Ubicación", "Location"), "contacts": ("Contactos", "Contacts"), "calendars": ("Calendarios", "Calendars"),
          "reminders": ("Recordatorios", "Reminders"), "photos": ("Fotos", "Photos"), "speech": ("Reconocimiento de voz", "Speech recognition")}


def wanted(s: Scene, ask: dict[str, Any]) -> str:
    kind, title = str(ask.get("kind") or ""), str(ask.get("target") or "")
    if kind == "service":
        title = str(ask.get("origin") or title).removeprefix("https://")
    elif kind == "folder":
        title = str(ask.get("suggest") or title)
    elif kind == "access" and title in ACCESS:
        title = s.say(*ACCESS[title])
    if kind in KINDS:
        title = f"{s.say(*KINDS[kind])}: {title}"
    alone = s.say("puede enviar cambios por su cuenta", "it may send changes by itself") if ask.get("background") else ""
    optional = s.say("opcional", "optional") if ask.get("optional") else ""
    return " · ".join(one for one in (title, alone, s.words(ask.get("purpose")), optional) if one)
