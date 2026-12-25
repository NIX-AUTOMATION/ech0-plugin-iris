"""Notifications (nix.notify@1): what ECH0 told the person, one by one, and where each one leads."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .marks import PLUGINS, of_plugin
from .scene import Quiet, Scene

# A page of the panel and the one of Iris that is the same.
PAGES = {"chat": "chat", "artifacts": "artifacts", "tienda": "store", "plugins": "plugins", "orbit": "orbit", "ayuda": "reports",
         "permisos": "permits", "eventos": "activity", "guias": "guides", "inicio": "home", "ajustes": "settings", "memoria": "memory"}


def titles(s: Scene) -> dict[str, str]:
    """The plugins' own titles."""
    rows = (s.read("nix.marketplace", "plugins.list", fresh=20.0) or {}).get("plugins") or [] if s.ech0.there("nix.marketplace") else []
    return {str(one.get("name")): s.words(one.get("title"), str(one.get("name"))) for one in rows}


def sender(s: Scene, source: str, names: dict[str, str]) -> tuple[str, str]:
    """Who sent it, and its mark."""
    if source.startswith("agent:") or source == "agent":
        return s.agent, "agent"
    return names.get(source) or ("" if source == "ech0" else source.capitalize()) or "ECH0", of_plugin(source) if source in PLUGINS else "bell"


def worded(s: Scene, one: Mapping[str, Any], part: str) -> str:
    """The `title` or the `body` of a notice in the language of the glass, when it came in both."""
    return str((one.get(f"{part}_en") if s.language == "en" else "") or one.get(part) or "")


def notices(s: Scene) -> dict:
    found, name = s.need("nix.notify", "list", {"limit": 45}), s.say("Notificaciones", "Notifications")
    items, names = found.get("items") or [], titles(s)
    moments = {"left": "@home"}
    if not items:
        return s.page(name, [s.mark("bell", 233, 200, 72), s.text(s.say("No tienes avisos", "You have no notices"), 278, 26, "soft")],
                      on=moments, refresh=10)
    rows = []
    for one in items:
        who, mark = sender(s, str(one.get("source") or ""), names)
        rows.append({"mark": mark, "title": worded(s, one, "title"), "over": f"{who} · {s.ago(one.get('at'))}",
                     "do": f"go:notice:{one['id']}", "end": "" if one.get("read") else "live"})
    foot = [*([(s.say("Marcar leídas", "Mark as read"), "read")] if found.get("unread") else []), (s.say("Limpiar", "Clear"), "clear")]
    return s.list(name, rows, story=True, turn="go:notices:", at=s.sheet, foot=foot, on=moments, refresh=10)


def notice(s: Scene) -> dict:
    items = s.need("nix.notify", "list", {"limit": 200}).get("items") or []
    one = next((one for one in items if one.get("id") == s.arg), None)
    if one is None:
        raise Quiet("the notice is gone")
    who, mark = sender(s, str(one.get("source") or ""), titles(s))
    page = PAGES.get(str(one.get("url") or "").removeprefix("/v1/").split("#")[0].split("?")[0])
    does = [*([(s.say("Ver", "See it"), f"go:{page}")] if page else []), (s.say("Borrar", "Delete"), f"drop:{s.arg}")]
    body = " ".join(worded(s, one, "body").split())
    return s.plain(s.say("Notificaciones", "Notifications"), mark if mark != "bell" else "notifications", worded(s, one, "title") or who,
                   f"{body}\n{who} · {s.ago(one.get('at'))}" if body else f"{who} · {s.ago(one.get('at'))}", does)


def opened(s: Scene, arg: str) -> None:
    """Coming to one is reading it, for the person: one the AI opens on the glass stays unread."""
    if s.sure:
        s.do("nix.notify", "read", {"id": arg})


def read(s: Scene, _which: str, _value: str) -> None:
    s.try_("nix.notify", "read", {"all": True})


def clear(s: Scene, _which: str, _value: str) -> None:
    s.try_("nix.notify", "clear", {"all": True}, s.say("Limpio", "Cleared"))
    s.place.arg = ""


def drop(s: Scene, which: str, _value: str) -> None:
    if s.try_("nix.notify", "clear", {"id": which}, s.say("Borrado", "Deleted")) is not None:
        s.back()


def tell(s: Scene) -> dict:
    """Who may tell the person things."""
    found, names = s.need("nix.notify", "settings.get"), titles(s)
    rows = [{"mark": "moon", "title": s.say("No molestar", "Do not disturb"), "note": s.say("nada suena ni brilla", "nothing sounds or lights"),
             "on": bool(found.get("dnd")), "do": "dnd"}]
    for one in found.get("sources") or []:
        who, mark = sender(s, str(one.get("source") or ""), names)
        rows.append({"mark": mark, "title": who, "note": s.say("puede avisarte", "may tell you") if one.get("allowed") else s.say("callado", "silent"),
                     "on": bool(one.get("allowed")), "do": f"allow:{one['source']}"})
    return s.list(s.say("Notificaciones", "Notifications"), rows, turn="go:tell:", at=s.sheet, foot=[(s.say("Ver avisos", "See them"), "go:notices")])


def dnd(s: Scene, _which: str, _value: str) -> None:
    s.try_("nix.notify", "settings.set", {"dnd": not (s.need("nix.notify", "settings.get").get("dnd"))})


def allow(s: Scene, which: str, _value: str) -> None:
    now = next((one for one in s.need("nix.notify", "settings.get").get("sources") or [] if one.get("source") == which), None)
    if now:
        s.try_("nix.notify", "settings.set", {"source": which, "allowed": not now.get("allowed")})


SCREENS = {"notices": notices, "notice": notice, "tell": tell}
ACTS = {"read": read, "clear": clear, "drop": drop, "dnd": dnd, "allow": allow}
SURE = frozenset(ACTS)
