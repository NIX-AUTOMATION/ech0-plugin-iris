"""Actividad: who did what in ECH0 (nix.activity@1), in the same words as its own page."""

from __future__ import annotations

import re
from typing import Any

from .marks import of_plugin
from .scene import Quiet, Scene

PAGE = 45
WORDS = {
    "SoulChanged": ("Cambió la personalidad de tu IA", "Your AI's personality changed"),
    "AgentToolsChanged": ("Cambiaron las herramientas de tu IA", "Your AI's tools changed"),
    "ArtifactDeleted": ("Se borró un artefacto", "An artifact was deleted"),
    "PluginsChanged": ("Cambiaron los plugins", "The plugins changed"),
    "PackageChanged": ("Cambió un plugin", "A plugin changed"),
    "PluginUpdatedByItself": ("Un plugin se actualizó solo", "A plugin updated by itself"),
    "ToolsChanged": ("Cambiaron las herramientas", "The tools changed"),
    "ToolCalling": ("Tu IA empezó a usar una herramienta", "Your AI started using a tool"),
    "ToolCalled": ("Se usó una herramienta", "A tool was used"),
    "AgentActivity": ("Tu IA está trabajando", "Your AI is working"),
    "PublicationChanged": ("Cambió algo publicado", "Something published changed"),
    "OwnerSignedIn": ("Entraste a tu cuenta", "You signed in"),
    "OwnerSignedOut": ("Saliste de tu cuenta", "You signed out"),
    "DevicesChanged": ("Cambiaron tus computadoras", "Your computers changed"),
    "ProfilesChanged": ("Cambiaron los perfiles", "The profiles changed"),
    "RevocationsChanged": ("Cambió la lista de plugins retirados", "The list of withdrawn plugins changed"),
    "PluginRevoked": ("Se retiró un plugin", "A plugin was withdrawn"),
    "TunnelWatch": ("Cambió la conexión de ECH0 con internet", "ECH0's link to the internet changed"),
    "OwnDomainChanged": ("Cambió tu dominio propio", "Your own domain changed"),
    "PluginInstalledLocally": ("Se instaló un plugin hecho aquí", "A plugin made here was installed"),
    "PluginPublished": ("Se publicó un plugin", "A plugin was published"),
    "CardChanged": ("Cambió una tarjeta de Inicio", "A Home card changed"),
    "FaceChanged": ("Cambió una cara de Iris", "A face of Iris changed"),
}
KINDS = {"plugins": ("Plugins", "Plugins"), "store": ("Marketplace", "Marketplace"), "oauth": ("Conexiones", "Connections"),
         "cuenta": ("Cuenta", "Account"), "artifacts": ("Artefactos", "Artifacts"), "memoria": ("Memoria", "Memory"),
         "pantalla": ("Pantalla", "Screen"), "core": ("ECH0", "ECH0"), "tools": ("Herramientas", "Tools"),
         "system": ("Sistema", "System"), "mcp": ("MCP", "MCP"), "panel": ("Panel", "Panel")}


def line(s: Scene, event: dict[str, Any]) -> str:
    """What happened, in one line."""
    kind, data = str(event.get("type") or ""), event.get("data")
    data = data if isinstance(data, dict) else {}
    if kind.startswith("journal."):
        words = s.say(*KINDS.get(kind[8:], (kind[8:].capitalize(),) * 2))
        return f"{words}: {data['detail']}" if data.get("detail") else words
    summary, title = s.words(data.get("summary")), s.words(event.get("plugin_title"))
    if summary:
        return f"{title}: {summary}" if title else summary[:1].upper() + summary[1:]
    if data.get("contract") and data.get("operation"):
        return s.say(f"Cambio en {title}", f"A change in {title}") if title else s.say("Un cambio desde una pantalla", "A change from a screen")
    spaced = re.sub(r"[._\-:/@]+", " ", re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", kind)).strip()
    words = s.say(*WORDS[kind]) if kind in WORDS else spaced[:1].upper() + spaced[1:] or s.say("Algo pasó", "Something happened")
    return f"{words}: {event['subject']}" if event.get("subject") else words


def who(s: Scene, event: dict[str, Any]) -> tuple[str, str]:
    """Its name and its mark."""
    actor = event.get("actor") if isinstance(event.get("actor"), dict) else {}
    if actor.get("who") == "owner":
        return s.say("Tú", "You"), "user"
    if actor.get("who") == "agent":
        return s.say(f"La IA de {actor['name']}", f"{actor['name']}'s AI") if actor.get("name") else s.say("Tu IA", "Your AI"), "agent"
    if actor.get("who") == "outside":
        return actor.get("name") or s.say("Otra persona", "Someone else"), "people"
    return s.words(event.get("source_title"), "ECH0"), of_plugin(str(event.get("source") or ""))


def activity(s: Scene) -> dict:
    now = s.note("whose", "all")
    asked = {"limit": PAGE, **({"who": now} if now != "all" else {})}
    events = s.need("nix.activity", "list", asked).get("events") or []
    tabs = s.tabs([("all", s.say("Todo", "All")), ("owner", s.say("Tú", "You")), ("agent", s.say("Tu IA", "Your AI"))], 118, now, "whose")
    rows = [{"mark": who(s, e)[1], "title": line(s, e), "over": f"{who(s, e)[0]} · {s.ago(e.get('time'))}", "do": f"go:event:{e['id']}"} for e in events]
    name = s.say("Actividad", "Activity")
    if not rows:
        return s.page(name, [*tabs, s.text(s.say("Nada todavía", "Nothing yet"), 250, 26, "soft")])
    return s.list(name, rows, begin=226, head=tabs, story=True, turn="go:activity:", at=int(s.arg or 0), refresh=20)


def event(s: Scene) -> dict:
    one = s.need("nix.activity", "get", {"id": s.arg}, fresh=60)
    one = one.get("event", one) if isinstance(one, dict) else {}
    if not one.get("type"):
        raise Quiet("the event is gone")
    name, mark = who(s, one)
    via = {"panel": ("desde esta computadora", "from this computer"), "tunnel": ("desde internet", "from the internet"),
           "mcp": ("por la conexión de tu IA", "through your AI's connection"), "orbit": ("por Orbit", "through Orbit")}
    way = via.get((one.get("actor") or {}).get("via"))
    at, title = s.when(one.get("time")), line(s, one)
    y = 160 + s.tall(title, 26, 340, 3)
    facts = [(s.say("Quién", "Who"), name), (s.say("Cuándo", "When"), f"{s.ago(one.get('time'))}, {at:%H:%M}" if at else ""),
             (s.say("Desde dónde", "From where"), s.say(*way) if way else ""), (s.say("En qué parte", "In which part"), s.words(one.get("source_title")))]
    facts = [(label, value) for label, value in facts if value]
    return s.page(s.say("Actividad", "Activity"), [s.mark(mark, 233, 112, 72), s.text(title, 160 + s.tall(title, 26, 340, 3) / 2, 26, w=340, lines=3),
                                                   *s.facts(facts, y + 30)], tall=y + 40 + len(facts) * 76 + 30)


def whose(s: Scene, which: str, _value: str) -> None:
    s.state.notes["whose"] = which if which in ("owner", "agent") else "all"
    s.place.arg = ""


SCREENS = {"activity": activity, "event": event}
ACTS = {"whose": whose}
SURE: frozenset = frozenset()
