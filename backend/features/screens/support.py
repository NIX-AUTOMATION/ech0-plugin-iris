"""Help (nix.support@1): telling NIX something and what it answers; and the guides of the plugins (nix.guide@1)."""

from __future__ import annotations

from ech0_plugin import errors

from ...domain.numbers import counted
from .marks import of_plugin
from .scene import Quiet, Scene
from .store import owned, titled


def help_(s: Scene) -> dict:
    rows = [{"mark": "edit", "title": s.say("Un problema", "A problem"), "note": s.say("cuéntaselo a NIX", "tell NIX about it"), "do": "report:problem", "ask": s.say("¿Qué pasó?", "What happened?")},
            {"mark": "energy", "title": s.say("Una idea", "An idea"), "note": s.say("mándasela a NIX", "send it to NIX"), "do": "report:idea", "ask": s.say("¿Cuál es tu idea?", "What is your idea?")},
            {"mark": "bell", "title": s.say("Mis reportes", "My reports"), "note": s.say("y lo que te contestan", "and what they answer"), "do": "go:reports"},
            *([{"mark": "guide", "title": s.say("Guías", "Guides"), "note": s.say("paso a paso", "step by step"), "do": "go:guides"}] if s.ech0.there("nix.guide") else [])]
    return s.list(s.say("Ayuda", "Help"), rows)


def reports(s: Scene) -> dict:
    """Only the person sees them: they are read when they come in."""
    name = s.say("Mis reportes", "My reports")
    found = s.mine("nix.support", "reports.list")
    if found is None:
        raise Quiet("reports.list")
    states = {"solved": ("Resuelto", "Solved"), "closed": ("Cerrado", "Closed"), "answered": ("Te contestaron", "Answered"), "open": ("Recibido", "Received"), "new": ("Recibido", "Received")}
    rows = [{"mark": "edit", "title": str(one.get("text") or one.get("title") or one.get("subject") or ""), "over": f"{s.say(*states.get(str(one.get('state') or one.get('status')), ('Enviado', 'Sent')))} · {s.ago(one.get('created_at') or one.get('at'))}",
             "end": "live" if one.get("unread") else ""} for one in found.get("reports") or []]
    if not rows:
        return s.plain(name, "guide", s.say("No has enviado ninguno", "You have sent none"))
    return s.list(name, rows, story=True, turn="go:reports:", at=s.sheet)


def report(s: Scene, which: str, value: str) -> None:
    if not value.strip():
        return
    if s.requester is None or not s.sure:
        raise errors.Refused("only the person's own touch sends a report")

    def send(t: Scene) -> None:
        if not t.do_here("nix.support", "report.send", {"kind": which if which in ("problem", "idea") else "problem", "text": value, "lang": t.language}, timeout=60.0).get("sent"):
            raise errors.Failed("not sent")
    s.later(s.say("Ayuda", "Help"), s.say("Enviando", "Sending"), s.say("Tu reporte llegó a NIX", "Your report reached NIX"), send)


def guides(s: Scene) -> dict:
    names = {one["name"]: titled(s, one) for one in owned(s)} if s.ech0.there("nix.marketplace") else {}
    rows = [{"mark": of_plugin(one["name"]) or "guide", "title": names.get(one["name"], "ECH0"), "note": s.say(f"{one['steps']} pasos", f"{one['steps']} steps"), "do": f"go:guide:{one['name']}"}
            for one in s.need("nix.guide", "guides.list", fresh=60.0) if one.get("steps") and (one.get("name") in names or one.get("name") == "ech0")]
    return s.list(s.say("Guías", "Guides"), rows, turn="go:guides:", at=s.sheet)


def guide(s: Scene) -> dict:
    which, _, at = s.arg.partition(":")
    steps = (s.need("nix.guide", "guides.get", {"name": which}, fresh=60.0) or {}).get("steps") or []
    i = min(counted(at), len(steps) - 1)
    if i < 0:
        raise Quiet("the guide is empty")
    last = i == len(steps) - 1
    return s.plain(s.say("Guías", "Guides"), of_plugin(which) or "guide", s.words(steps[i].get("title")), s.words(steps[i].get("text")),
                   [(s.say("Listo", "Done"), "@back") if last else (s.say(f"Siguiente ({i + 1} de {len(steps)})", f"Next ({i + 1} of {len(steps)})"), f"step:{which}:{i + 1}")])


def step(s: Scene, which: str, _value: str) -> None:
    s.go("guide", which, instead=True)


SCREENS = {"help": help_, "reports": reports, "guides": guides, "guide": guide}
ACTS = {"report": report, "step": step}
SURE = frozenset({"report"})
