"""The plugins made here with the person's AI (nix.maker@1), and what of theirs is public (nix.publish@1)."""

from __future__ import annotations

from .chat import send
from .marks import of_plugin
from .scene import Scene
from .store import titled


def maker(s: Scene) -> dict:
    """What the person's AI made here."""
    rows = [{"mark": of_plugin(str(one.get("name"))), "title": titled(s, one), "do": f"go:package:{one['name']}" if one.get("installed", True) else "",
             "note": " · ".join(x for x in (str(one.get("version") or ""), s.say("publicado", "published") if one.get("published") else "") if x)}
            for one in s.need("nix.maker", "sources.list").get("sources") or [] if one.get("name")]
    rows.append({"mark": "plugin-maker", "title": s.say("Pedir uno nuevo", "Ask for a new one"), "note": s.say(f"dile a {s.agent} qué quieres", f"tell {s.agent} what you want"),
                 "do": "wish", "ask": s.say("¿Qué plugin quieres?", "Which plugin do you want?")})
    return s.list(s.say("Hechos con tu IA", "Made with your AI"), rows, turn="go:maker:", at=s.sheet)


def publishing(s: Scene) -> dict:
    found = s.need("nix.publish", "publications.list")
    rows = [{"mark": "artifacts", "title": s.words(one.get("title"), str(one.get("name") or "")), "note": s.say("Público", "Public"), "end": "live"}
            for one in found if isinstance(one, dict)] or [{"mark": "artifacts", "title": s.say("Nada público", "Nothing public"), "note": s.say("tus artefactos son tuyos", "your artifacts are yours")}]
    return s.list(s.say("Publicar", "Publish"), rows, turn="go:publishing:", at=s.sheet)


def wish(s: Scene, _which: str, value: str) -> None:
    """The plugin the person wants, asked of their AI in the conversation."""
    if value.strip():
        send(s, "", s.say(f"Quiero un plugin: {value}", f"I want a plugin: {value}"))


SCREENS = {"maker": maker, "publishing": publishing}
ACTS = {"wish": wish}
SURE = frozenset(ACTS)
