"""Artifacts (nix.artifacts@1): what the person's AI made; Iris opens them on the computer, pins them and turns apps on."""

from __future__ import annotations

from typing import Any

from .scene import Quiet, Scene


def made(s: Scene) -> list[dict[str, Any]]:
    """Each with the app of its name, pinned ones first, then the newest."""
    found, apps = s.ech0.together(("nix.artifacts", "artifacts.list"), ("nix.artifacts", "apps.list"))
    if found is None:
        raise Quiet("artifacts.list")
    of = {one.get("name"): one for one in apps or [] if isinstance(one, dict)}
    rows = [{**one, "app": of.get(one.get("name"))} for one in found if isinstance(one, dict) and one.get("name")]
    return sorted(rows, key=lambda one: (not one.get("pinned"), -(float(one["modified"]) if isinstance(one.get("modified"), (int, float)) else 0)))


def named(s: Scene, one: dict[str, Any]) -> str:
    return s.words(one.get("title")) or str(one["name"])


def artifacts(s: Scene) -> dict:
    rows, name = [], s.say("Artefactos", "Artifacts")
    for one in made(s):
        app, on = one["app"], bool((one["app"] or {}).get("running"))
        under: dict[str, str | int] = {"note": s.say("Corriendo", "Running") if on else s.say("Apagado", "Off")} if app else {"lines": 2}
        rows.append({"mark": "artifacts", "title": named(s, one), **under, "do": f"go:artifact:{one['name']}",
                     "end": "live" if on else "ink" if one.get("pinned") else ""})
    if not rows:
        return s.plain(name, "artifacts", s.say("Todavía no hay ninguno", "There are none yet"),
                       s.say("Pídele a tu IA una página o una app y sale aquí.", "Ask your AI for a page or an app and it shows here."), refresh=15)
    return s.list(name, rows, turn="go:artifacts:", at=s.sheet, refresh=15)


def artifact(s: Scene) -> dict:
    one = next((one for one in made(s) if one["name"] == s.arg), None)
    if one is None:
        raise Quiet("the artifact is gone")
    app, on = one["app"], bool((one["app"] or {}).get("running"))
    does = [(s.say("Ver en la computadora", "See it on the computer"), f"show:{s.arg}")]
    if app:
        does.append((s.say("Apagar", "Turn off") if on else s.say("Encender", "Turn on"), f"app:{s.arg}"))
    does.append((s.say("Quitar de fijados", "Unpin") if one.get("pinned") else s.say("Fijar", "Pin"), f"pin:{s.arg}"))
    note = (s.say("Corriendo", "Running") if on else s.say("Apagado", "Off")) if app else s.ago(one.get("modified"))
    return s.plain(s.say("Artefactos", "Artifacts"), "artifacts", named(s, one), note, does, refresh=15)


def show(s: Scene, which: str, _value: str) -> None:
    s.try_("nix.artifacts", "artifacts.show", {"name": which}, s.say(f"Abierto en {s.here}", f"Open on {s.here}"))


def pin(s: Scene, which: str, _value: str) -> None:
    on = next((bool(one.get("pinned")) for one in made(s) if one["name"] == which), False)
    s.try_("nix.artifacts", "artifacts.pin", {"name": which, "pinned": not on},
           s.say("Ya no está fijado", "Unpinned") if on else s.say("Fijado", "Pinned"))


def app(s: Scene, which: str, _value: str) -> None:
    on = next((bool((one["app"] or {}).get("running")) for one in made(s) if one["name"] == which), False)
    s.try_("nix.artifacts", "apps.stop" if on else "apps.start", {"name": which},
           s.say("Apagado", "Off") if on else s.say("Encendido", "On"))


SCREENS = {"artifacts": artifacts, "artifact": artifact}
ACTS = {"show": show, "pin": pin, "app": app}
SURE = frozenset(ACTS)
