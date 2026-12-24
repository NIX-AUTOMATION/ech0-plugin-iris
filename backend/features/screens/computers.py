"""The person's computers (nix.orbit@1): which one Iris is in, which are on, and what goes from one to the other."""

from __future__ import annotations

from typing import Any

from .scene import Quiet, Scene, fields

STATES = {"on": ("Encendida", "On"), "off": ("Apagada", "Off"), "this_computer": ("Estás aquí", "You are here"),
          "shared": ("Compartida contigo", "Shared with you")}


def all_of(s: Scene) -> list[dict[str, Any]]:
    """The computers, each with whether it answers now."""
    found = s.need("nix.orbit", "devices.list", fresh=10.0)
    rows = [{**one} for one in found.get("devices") or [] if one.get("id") and one.get("kind", "computer") in ("computer", "cloud")]
    asked = [one for one in rows if not one.get("self") and one.get("state") in ("unchecked", None)]
    answers = s.ech0.together(*(("nix.orbit", "peers.ping", {"device": one["id"]}) for one in asked))
    for one, answer in zip(asked, map(fields, answers), strict=True):
        one["state"] = str(answer.get("state") or ("on" if answer.get("online") else "off"))
    return sorted(rows, key=lambda one: (not one.get("self"), not one.get("principal"), str(one.get("name")).casefold()))


def state(s: Scene, one: dict[str, Any]) -> str:
    if one.get("self"):
        return s.say(*STATES["this_computer"])
    if one.get("relation") not in ("own", None):
        return s.say(*STATES["shared"])
    return s.say(*STATES["on" if one.get("state") == "on" or one.get("online") else "off"])


def row(s: Scene, one: dict[str, Any]) -> dict[str, Any]:
    on = one.get("self") or one.get("state") == "on" or one.get("online")
    return {"mark": "computer", "title": one.get("name") or "ECH0", "note": state(s, one), "do": f"go:device:{one['id']}",
            "end": "check" if one.get("self") else "live" if on else "quiet", "dim": not on}


def computers(s: Scene) -> dict:
    return s.list(s.say("Computadoras", "Computers"), [row(s, one) for one in all_of(s)], turn="go:computers:", at=s.sheet, refresh=20)


def device(s: Scene) -> dict:
    one = next((one for one in all_of(s) if one["id"] == s.arg), None)
    if one is None:
        raise Quiet("the computer is gone")
    system = {"darwin": "Mac", "macos": "Mac", "linux": "Linux", "windows": "Windows", "win32": "Windows"}.get(str(one.get("platform")), "")
    facts = [system, f"ECH0 {one['app_version']}" if one.get("app_version") else "", state(s, one), s.say("principal", "main one") if one.get("principal") else ""]
    words = " · ".join(x for x in facts if x)
    if one.get("hostname") and not one.get("self"):
        words += "\n" + s.say(f"Para usarla desde Iris, entra con su dirección: {one['hostname']}",
                              f"To use it from Iris, go in with its address: {one['hostname']}")
    return s.plain("Orbit", "computer", one.get("name") or "ECH0", words, [] if one.get("self") else [(s.say("Cambiar", "Change"), "@settings")])


def orbit(s: Scene) -> dict:
    here = all_of(s)
    rows = [{"mark": "computer", "title": s.say("Computadoras", "Computers"), "note": s.say(f"{len(here)} en tu cuenta", f"{len(here)} in your account"), "do": "go:computers"},
            {"mark": "sync", "title": s.say("Sincronización", "Sync"), "note": s.say("entre tus computadoras", "between your computers"), "do": "go:sync"},
            {"mark": "people", "title": s.say("Personas", "People"), "note": s.say("se ven en la computadora", "they are seen on the computer")}]
    return s.list("Orbit", rows, refresh=30)


def sync(s: Scene) -> dict:
    """What goes from one computer to the other. It is changed in the panel: the door asks for it there."""
    found = s.need("nix.orbit", "sync.status")
    states = {"off": ("apagada", "off"), "up_to_date": ("al día", "up to date"), "pulling": ("pasando ahora", "going now"),
              "waiting": ("espera a la otra", "waits for the other one"), "checking": ("mirando", "looking"),
              "blocked": ("no pudo", "it could not"), "not_there": ("la otra no lo tiene", "the other one does not have it")}
    marks = {"memory": "memory", "agent": "agent", "plugins": "marketplace", "artifacts": "artifacts"}
    rows = [{"mark": marks.get(str(one.get("set")), ""), "title": s.words(one.get("title"), str(one.get("set"))),
             "note": s.say(*states.get(str(one.get("state")), ("", ""))), "end": "check" if one.get("state") == "up_to_date" else "warn" if one.get("state") == "blocked" else "quiet"}
            for one in found.get("sets") or []]
    on = found.get("on") is True
    head = [s.text(s.say("Encendida", "On") if on else s.say("Apagada: se enciende en la computadora", "Off: it is turned on on the computer"), 100, 20, "soft", w=300)]
    return s.list(s.say("Sincronización", "Sync"), rows, begin=170, head=head, refresh=15)


SCREENS = {"computers": computers, "device": device, "orbit": orbit, "sync": sync}
ACTS: dict = {}
SURE: frozenset = frozenset()
