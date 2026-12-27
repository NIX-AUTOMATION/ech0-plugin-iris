"""What the rest of ECH0's plugins open: permissions, the AI's door, the plugins made here, what is public, help and
guides; and the page that waits for something the person confirms on the computer."""

from __future__ import annotations

from ech0_plugin import errors

from .marks import of_plugin
from .scene import Quiet, Scene
from .store import owned, titled

NEEDS = {"granted": ("Dado", "Given"), "missing": ("Falta", "Missing"), "denied": ("Falta", "Missing"), "unknown": ("Sin preguntar", "Not asked")}
SIGNS = {"mic": "mic", "microphone": "mic", "camera": "iris", "screen": "computer-screen", "accessibility": "pointer", "calendar": "clock",
         "contacts": "people", "photos": "palette", "location": "globe", "notifications": "bell", "network": "wifi", "input": "keyboard"}


def permits(s: Scene) -> dict:
    """What the computer gives ECH0; asking for one opens the system's own question there."""
    found = [one for one in s.need("nix.permissions", "capabilities.list", fresh=5.0) if one.get("state") != "not_applicable"]
    rows = []
    for one in sorted(found, key=lambda one: one.get("state") == "granted"):
        given, sign = one.get("state") == "granted", next((sign for key, sign in SIGNS.items() if key in str(one.get("id"))), "permissions")
        rows.append({"mark": sign, "title": s.words(one.get("title"), str(one.get("id"))), "note": s.say(*NEEDS.get(str(one.get("state")), ("", ""))),
                     "end": "check" if given else "warn", **({} if given or one.get("action") in (None, "none") else {"do": f"permit:{one['id']}"})})
    return s.list(s.say("Permisos", "Permissions"), rows, turn="go:permits:", at=int(s.arg or 0), refresh=10)


def permit(s: Scene, which: str, _value: str) -> None:
    one = next((one for one in s.need("nix.permissions", "capabilities.list") if one.get("id") == which), {})
    title = s.words(one.get("title"), which)
    try:
        s.do_here("nix.permissions", "capabilities.act", {"id": which})
        s.tell(s.say(f"Mira en {s.here}", f"Look at {s.here}"))
    except errors.CallError as err:
        s.failed(title, err)


def mcp(s: Scene) -> dict:
    """Who of the person's AIs comes in, and with what."""
    now, claude, tools, keys = s.reach.together(("nix.mcp@2", "server.get"), ("nix.mcp@2", "claude_code.get"), ("nix.mcp@2", "tools.list"),
                                                ("nix.mcp@2", "keys.list"))
    if not isinstance(now, dict):
        raise Quiet("server.get")
    rows = [{"mark": "mcp", "title": s.say("Tu IA llega aquí", "Your AI gets here"), "note": s.say("a esta computadora", "to this computer"), "on": bool(now.get("running")), "do": "server"}]
    if isinstance(tools, list):
        on = sum(bool(one.get("enabled")) for one in tools)
        rows.append({"mark": "settings", "title": s.say("Herramientas", "Tools"), "note": s.say(f"{on} encendidas", f"{on} on"), "do": "go:tools"})
    if isinstance(claude, dict) and claude.get("installed"):
        rows.append({"mark": "agent", "title": "Claude Code", "note": s.say("Conectado", "Connected") if claude.get("connected") else s.say("Sin conectar", "Not connected"),
                     "end": "live" if claude.get("connected") else "quiet"})
    for one in keys if isinstance(keys, list) else []:
        used = s.ago(one.get("last_used") or one.get("used_at"))
        rows.append({"mark": "agent", "title": str(one.get("name") or ""), "note": used or s.say("con su llave", "with its key"), "end": "live"})
    return s.list("MCP", rows, turn="go:mcp:", at=int(s.arg or 0), refresh=20)


def server(s: Scene, _which: str, _value: str) -> None:
    s.try_("nix.mcp@2", "server.toggle")


def tools(s: Scene) -> dict:
    """What the AI may do, in the groups the panel has."""
    rows = [{"mark": "", "title": s.words(one.get("title"), str(one.get("id"))), "note": s.say(f"{len(one.get('tools') or [])} herramientas", f"{len(one.get('tools') or [])} tools"),
             "on": bool(one.get("allowed")), "do": f"may:{one['id']}"} for one in s.need("nix.mcp@2", "capabilities.list") if one.get("id")]
    return s.list(s.say("Herramientas", "Tools"), rows, turn="go:tools:", at=int(s.arg or 0))


def may(s: Scene, which: str, _value: str) -> None:
    now = next((one for one in s.need("nix.mcp@2", "capabilities.list") if one.get("id") == which), None)
    if now:
        s.try_("nix.mcp@2", "capability.set", {"capability": which, "allowed": not now.get("allowed")})


def maker(s: Scene) -> dict:
    """«Hechos con tu IA»."""
    rows = [{"mark": of_plugin(str(one.get("name"))), "title": titled(s, one), "do": f"go:package:{one['name']}" if one.get("installed", True) else "",
             "note": " · ".join(x for x in (str(one.get("version") or ""), s.say("publicado", "published") if one.get("published") else "") if x)}
            for one in s.need("nix.maker", "sources.list").get("sources") or [] if one.get("name")]
    rows.append({"mark": "plugin-maker", "title": s.say("Pedir uno nuevo", "Ask for a new one"), "note": s.say(f"dile a {s.agent} qué quieres", f"tell {s.agent} what you want"),
                 "do": "wish", "ask": s.say("¿Qué plugin quieres?", "Which plugin do you want?")})
    return s.list(s.say("Hechos con tu IA", "Made with your AI"), rows, turn="go:maker:", at=int(s.arg or 0))


def publishing(s: Scene) -> dict:
    found = s.need("nix.publish", "publications.list")
    rows = [{"mark": "artifacts", "title": s.words(one.get("title"), str(one.get("name") or "")), "note": s.say("Público", "Public"), "end": "live"}
            for one in found if isinstance(one, dict)] or [{"mark": "artifacts", "title": s.say("Nada público", "Nothing public"), "note": s.say("tus artefactos son tuyos", "your artifacts are yours")}]
    return s.list(s.say("Publicar", "Publish"), rows, turn="go:publishing:", at=int(s.arg or 0))


# ── help ──
def help_(s: Scene) -> dict:
    rows = [{"mark": "edit", "title": s.say("Un problema", "A problem"), "note": s.say("cuéntaselo a NIX", "tell NIX about it"), "do": "report:problem", "ask": s.say("¿Qué pasó?", "What happened?")},
            {"mark": "energy", "title": s.say("Una idea", "An idea"), "note": s.say("mándasela a NIX", "send it to NIX"), "do": "report:idea", "ask": s.say("¿Cuál es tu idea?", "What is your idea?")},
            {"mark": "bell", "title": s.say("Mis reportes", "My reports"), "note": s.say("y lo que te contestan", "and what they answer"), "do": "go:reports"},
            *([{"mark": "guide", "title": s.say("Areyto", "Areyto"), "note": s.say("paso a paso", "step by step"), "do": "go:guides"}] if s.reach.there("nix.guide") else [])]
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
    return s.list(name, rows, story=True, turn="go:reports:", at=int(s.arg or 0))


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
    names = {one["name"]: titled(s, one) for one in owned(s)} if s.reach.there("nix.marketplace") else {}
    rows = [{"mark": of_plugin(one["name"]) or "guide", "title": names.get(one["name"], "ECH0"), "note": s.say(f"{one['steps']} pasos", f"{one['steps']} steps"), "do": f"go:guide:{one['name']}"}
            for one in s.need("nix.guide", "guides.list", fresh=60.0) if one.get("steps") and (one.get("name") in names or one.get("name") == "ech0")]
    return s.list(s.say("Areyto", "Areyto"), rows, turn="go:guides:", at=int(s.arg or 0))


def guide(s: Scene) -> dict:
    which, _, at = s.arg.partition(":")
    steps = (s.need("nix.guide", "guides.get", {"name": which}, fresh=60.0) or {}).get("steps") or []
    i = min(int(at or 0), len(steps) - 1)
    if i < 0:
        raise Quiet("the guide is empty")
    last = i == len(steps) - 1
    return s.plain(s.say("Areyto", "Areyto"), of_plugin(which) or "guide", s.words(steps[i].get("title")), s.words(steps[i].get("text")),
                   [(s.say("Listo", "Done"), "@back") if last else (s.say(f"Siguiente ({i + 1} de {len(steps)})", f"Next ({i + 1} of {len(steps)})"), f"step:{which}:{i + 1}")])


def step(s: Scene, which: str, _value: str) -> None:
    s.go("guide", which, instead=True)


# ── what takes a while ──
def waits(s: Scene) -> dict:
    now = s.state.waits
    if not now:
        raise Quiet("nothing to wait for")
    if now["ended"] is None:
        view = s.plain(now["name"], "computer", now["waiting"], s.say(f"Si {s.here} te pregunta algo, contéstale allí.", f"If {s.here} asks you something, answer it there."), refresh=3)
        return {**view, "awake": True, "canvas": [*view["canvas"], s.spin()]}
    return s.plain(now["name"], "ui" if now["well"] else "computer", now["ended"], "", [(s.say("Listo", "Done"), "@back")], sound="done" if now["well"] else "error")


SCREENS = {"permits": permits, "mcp": mcp, "tools": tools, "maker": maker, "publishing": publishing, "help": help_, "reports": reports, "guides": guides,
           "guide": guide, "waits": waits}
ACTS = {"permit": permit, "server": server, "may": may, "report": report, "step": step}
SURE = frozenset({"permit", "server", "may", "report"})
