"""Memory (nix.memory@1): the last things ECH0 remembers, and finding one."""

from __future__ import annotations

from typing import Any

from ...domain.letters import bare
from .scene import Quiet, Scene

KINDS = {"semantic": ("Dato", "Fact"), "episodic": ("Suceso", "Event"), "procedural": ("Habilidad", "Skill")}


def kind(s: Scene, one: dict[str, Any]) -> str:
    said = str(one.get("kind") or one.get("type") or "")
    return s.say(*KINDS[said]) if said in KINDS else said.capitalize() or s.say("Memoria", "Memory")


def rows_of(found: Any) -> list[dict[str, Any]]:
    if isinstance(found, dict):
        found = next((found[key] for key in ("memories", "items", "results", "hits") if isinstance(found.get(key), list)), [])
    return [one for one in found or [] if isinstance(one, dict) and one.get("id")]


def memory(s: Scene) -> dict:
    sought, name = s.note("recall", ""), s.say("Memoria", "Memory")
    found = s.need("nix.memory", "memories.recall", {"query": sought, "limit": 27}, fresh=10) if sought else \
        s.need("nix.memory", "memories.list", {"limit": 45})
    look = s.pill(f"«{sought[:14]}»" if sought else s.say("Buscar", "Search"), 118, 230, "recall", ask=s.say("Buscar en tu memoria", "Search your memory"))
    rows = [{"mark": "memory", "title": s.words(one.get("title")) or str(one.get("body") or "")[:80],
             "over": " · ".join(x for x in (kind(s, one), s.ago(one.get("created_at") or one.get("updated_at") or one.get("at"))) if x),
             "do": f"go:remembered:{one['id']}"} for one in rows_of(found)]
    if not rows:
        return s.page(name, [*look, s.text(s.say("Nada con eso", "Nothing with that") if sought else s.say("Todavía nada", "Nothing yet"), 250, 26, "soft")])
    foot = [(s.say("Ver las últimas", "See the last ones"), "recall")] if sought else []
    return s.list(name, rows, begin=226, head=look, story=True, turn="go:memory:", at=s.sheet, foot=foot)


def remembered(s: Scene) -> dict:
    one = s.need("nix.memory", "memories.get", {"id": s.arg})
    one = one.get("memory", one) if isinstance(one, dict) else {}
    if not one.get("id") or one.get("forgotten_at") or one.get("forgotten"):
        raise Quiet("the memory is gone")
    body = one.get("body")
    body = body if isinstance(body, str) else s.words(body)
    return s.plain(s.say("Memoria", "Memory"), "memory", s.words(one.get("title")) or kind(s, one), bare(body),
                   [(s.say("Olvidarlo", "Forget it"), f"forget:{s.arg}")])


def recall(s: Scene, _which: str, value: str) -> None:
    s.state.notes["recall"] = " ".join(value.split())[:60]
    s.place.arg = ""


def forget(s: Scene, which: str, _value: str) -> None:
    if s.try_("nix.memory", "memories.forget", {"id": which}, s.say("Olvidado", "Forgotten")) is not None:
        s.back()


SCREENS = {"memory": memory, "remembered": remembered}
ACTS = {"recall": recall, "forget": forget}
SURE = frozenset({"forget"})
