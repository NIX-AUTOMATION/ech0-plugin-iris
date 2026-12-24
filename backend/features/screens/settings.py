"""Settings: the panel's own, in its order, with the page of Iris itself. A row shows only where its plugin is."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ...domain import paint
from ...domain.glass import SIDE
from ...domain.kit import Thing
from ...domain.numbers import counted
from .scene import Scene, fields

Act = Callable[[Scene, str, str], None]
DARK_AFTER = (30, 60, 300, 0)  # seconds; 0 is never


def settings(s: Scene) -> dict:
    rows = [("user", s.say("Cuenta", "Account"), "go:account", "nix.account"), ("computer", s.say("Sistema", "System"), "go:system", "nix.host"),
            ("computer-screen", "Orbit", "go:orbit", "nix.orbit"), ("plugin-maker", "Plugins", "go:plugins", "nix.marketplace"),
            ("guard", s.say("Seguridad", "Security"), "go:security", "nix.guard"), ("globe", s.say("Red", "Network"), "go:net", "nix.account"),
            ("mcp", "MCP", "go:mcp", "nix.mcp@2"), ("bell", s.say("Notificaciones", "Notifications"), "go:tell", "nix.notify"),
            ("iris", "Iris", "go:iris", ""), ("energy", s.say("Energía", "Energy"), "go:energy", "nix.energy"),
            ("guide", s.say("Ayuda", "Help"), "go:help", "nix.support"), ("exit", s.say("Salir", "Sign out"), "@settings", "")]
    there = [{"mark": mark, "title": title, "do": do} for mark, title, do, needs in rows
             if not needs or s.ech0.there(needs)]
    return s.list(s.say("Ajustes", "Settings"), there, most=len(rows))


def account(s: Scene) -> dict:
    """The name comes from the account, for the person alone: it is read when they come in."""
    kept = (s.need("nix.account", "account.get", fresh=30.0).get("account")) or {}
    more = s.mine("nix.account", "details.get") or {}
    name, title = s.say("Cuenta", "Account"), str(more.get("name") or kept.get("slug") or "ECH0")
    facts = [(s.say("Correo", "E-mail"), str(more.get("email") or kept.get("email") or "")), (s.say("Dirección", "Address"), str(kept.get("hostname") or ""))]
    facts = [(label, value) for label, value in facts if value]
    return s.page(name, [s.box(233, 146, 92, 92, line=s.p["ink"], thick=1, opacity=s.p["edge"]), s.text(title[:1].upper(), 146, 44, x=233),
                         s.text(title, 222, 32, w=350, lines=1), s.text(s.say("Tu cuenta de NIX", "Your NIX account"), 258, 22, "soft"),
                         *s.facts(facts, 308)], tall=308 + len(facts) * 76 + 40)


def size(n: object) -> str:
    return f"{float(n) / 1e9:.0f} GB" if isinstance(n, (int, float)) else ""


def system(s: Scene) -> dict:
    host = s.need("nix.host", "host.get", fresh=4.0)
    return s.list(s.say("Sistema", "System"), [*_what_it_is(s, host), *_what_it_opens(s)], begin=296, head=_gauges(s, host), refresh=5)


def _gauges(s: Scene, host: dict[str, Any]) -> list[Thing]:
    """How busy the computer is."""
    memory, disk = host.get("memory") or {}, host.get("disk") or {}
    busy = [(s.say("Procesador", "Processor"), float(host.get("load") or 0) / 100),
            (s.say("Memoria", "Memory"), (memory.get("used") or 0) / (memory.get("total") or 1)),
            (s.say("Disco", "Disk"), 1 - (disk.get("free") or 0) / (disk.get("total") or 1))]
    return [thing for x, (label, part) in zip((119, 233, 347), busy) for thing in (
        *s.gauge(x, 158, part), s.text(f"{round(part * 100)}%", 158, 24, x=x), s.text(label, 222, 18, "quiet", x=x))]


def _what_it_is(s: Scene, host: dict[str, Any]) -> list[dict[str, Any]]:
    base, news = fields(s.read("ech0.base", "base.status", fresh=30.0)), fields(s.read("nix.host", "news.list", fresh=600.0))
    update, os_ = fields(base.get("update")), fields(host.get("os"))
    new = (update.get("available") or update.get("version")) if update.get("state") in ("available", "ready") else ""
    about = (str(os_.get("name") or ""), str(os_.get("version") or "").split(" ")[0], size(fields(host.get("memory")).get("total")))
    return [{"mark": "ui", "title": f"ECH0 {base.get('version') or news.get('version') or ''}".strip(),
             "note": s.say(f"Hay una nueva: {new}", f"There is a new one: {new}") if new else s.say("la versión de aquí", "the version here"), "end": "live" if new else ""},
            {"mark": "computer", "title": s.here, "note": " ".join(x for x in about if x)}]


def _what_it_opens(s: Scene) -> list[dict[str, Any]]:
    rows = [("palette", s.say("Apariencia", "Appearance"), backdrop(s), "go:look", ""),
            ("globe", s.say("Idioma", "Language"), s.say("Español", "English"), "go:language", ""),
            ("permissions", s.say("Permisos", "Permissions"), s.say("micrófono, cámara…", "microphone, camera…"), "go:permits", "nix.permissions"),
            ("system-events", s.say("Actividad", "Activity"), s.say("quién hizo qué", "who did what"), "go:activity", "nix.activity")]
    return [{"mark": mark, "title": title, "note": note, "do": do} for mark, title, note, do, needs in rows if not needs or s.ech0.there(needs)]


def backdrop(s: Scene) -> str:
    """The name of the panel's background."""
    return s.say(*paint.BACKDROPS[s.backdrop][:2])


def look(s: Scene) -> dict:
    """The panel's own: a change here is one there."""
    theme = str(s.look.get("theme") or "sistema")
    things = [*s.tabs([("noche", s.say("Noche", "Night")), ("dia", s.say("Día", "Day")), ("sistema", s.say("Auto", "Auto"))], 122, theme, "theme"),
              s.text(backdrop(s), 184, 22, "soft")]
    for i, (key, (_, _, colour)) in enumerate(paint.BACKDROPS.items()):
        x, y = 125 + i % 4 * 72, 246 + i // 4 * 72
        things += [s.box(x, y, 54, 54, colour, do=f"backdrop:{key}"), *([s.box(x, y, 66, 66, line=s.p["ink"], thick=2)] if key == s.backdrop else [])]
    return s.page(s.say("Apariencia", "Appearance"), things, tall=590)


def language(s: Scene) -> dict:
    rows = [{"mark": "globe", "title": title, "do": f"language:{key}", "end": "check" if s.language == key else ""} for key, title in (("es", "Español"), ("en", "English"))]
    return s.list(s.say("Idioma", "Language"), rows)


def security(s: Scene) -> dict:
    """What it is; it is changed on the computer, where it asks for the person's password."""
    now = s.need("nix.guard", "security.get")
    rows = [{"mark": "lock", "title": s.say("Pedir contraseña", "Ask for the password"), "note": s.say("para instalar o quitar", "to install or remove"),
             "end": "live" if now.get("on") else "quiet"},
            {"mark": "publish", "title": s.say("Publicar sola", "Publish by itself"), "note": s.say("tu IA, sin tu clic", "your AI, without your click"),
             "end": "live" if (now.get("auto_publish") or {}).get("on") else "quiet"}]
    view = s.list(s.say("Seguridad", "Security"), rows, refresh=20)
    view["canvas"].insert(-1, s.text(s.say("Se cambia en la computadora", "It is changed on the computer"), 356, 20, "soft"))
    return view


def net(s: Scene) -> dict:
    """How ECH0 is reached from outside: its address, and what is open."""
    kept = (s.need("nix.account", "account.get", fresh=30.0).get("account")) or {}
    web = s.read("nix.entry", "web_access.get") if s.ech0.there("nix.entry") else None
    mcp = s.read("nix.mcp@2", "server.get") if s.ech0.there("nix.mcp@2") else None
    rows = [{"mark": "globe", "title": s.say("Tu dirección", "Your address"), "note": str(kept.get("hostname") or s.say("sin cuenta", "no account")), "end": "live" if kept.get("hostname") else "quiet"}]
    if isinstance(web, dict):
        rows.append({"mark": "tunnel", "title": s.say("Entrar por internet", "Come in from the internet"), "note": s.say("abierto para ti", "open for you") if web.get("on") else s.say("cerrado", "closed"),
                     "end": "live" if web.get("on") else "quiet"})
    if isinstance(mcp, dict):
        rows.append({"mark": "mcp", "title": s.say("Tu IA llega aquí", "Your AI gets here"), "note": s.say("a esta computadora", "to this computer"), "do": "go:mcp", "end": "live" if mcp.get("running") else "quiet"})
    rows.append({"mark": "wifi", "title": s.say("El wifi de Iris", "Iris's wifi"), "note": str(s.device.said.get("network") or ""), "do": "@settings"})
    return s.list(s.say("Red", "Network"), rows, refresh=20)


def energy(s: Scene) -> dict:
    now = s.need("nix.energy", "keep_awake.get")
    rows = [{"mark": "energy", "title": s.say("No dormirse", "Stay awake"), "note": s.say("mientras tu IA trabaja", "while your AI works"),
             **({"on": bool(now.get("awake")), "do": "awake"} if now.get("can", True) else {"end": "quiet"})}]
    return s.list(s.say("Energía", "Energy"), rows, refresh=20)


def iris(s: Scene) -> dict:
    """This device: its light, its sound, when it goes dark, its wifi and its program."""
    own = s.device.settings
    slider = {"type": "slider", "y": 222, "w": 96, "h": 210, "color": s.p["ink"], "track": s.p["track"]}
    dark, new = own["dark_after"], s.devices.newer(s.device)
    after = s.say("nunca", "never") if not dark else s.say(f"a los {dark} segundos", f"after {dark} seconds") if dark < 120 else \
        s.say(f"a los {dark // 60} minutos", f"after {dark // 60} minutes")
    rows = [{"mark": "moon", "title": s.say("Se apaga sola", "Goes dark by itself"), "note": after, "do": "dark"},
            {"mark": "bell", "title": s.say("Seguir atenta", "Keep listening"), "note": s.say("aunque esté apagada", "even when it is dark"), "on": own["reach"], "do": "reach"},
            {"mark": "globe", "title": s.say("Idioma", "Language"), "note": s.say("Español", "English"), "do": "go:language"},
            {"mark": "wifi", "title": s.say("Wifi y salir", "Wifi and sign out"), "note": str(s.device.said.get("network") or ""), "do": "@settings"},
            {"mark": "iris", "title": s.say("Su programa", "Its program"), "note": s.say(f"Poner la {new}", f"Get {new}") if new else str(s.device.said.get("version") or ""),
             **({"do": "program", "end": "live"} if new else {})}]
    things = [{**slider, "x": 163, "value": own["light"], "do": "light"}, {**slider, "x": 303, "value": own["volume"], "do": "volume"},
              s.text(s.say(f"Luz {own['light']}", f"Light {own['light']}"), 352, 22, "soft", x=163),
              s.text(s.say(f"Sonido {own['volume']}", f"Sound {own['volume']}"), 352, 22, "soft", x=303), *s.rows(rows, 440)]
    return s.page("Iris", things, tall=max(SIDE, 440 + len(rows) * 86 + 20))


def own_setting(key: str, value_of: Callable[[Scene, str], object]) -> Act:
    """A setting of the device itself."""
    def act(s: Scene, _which: str, value: str) -> None:
        s.devices.set(s.device, {key: value_of(s, value)})
    return act


def next_dark(now: int) -> int:
    """The next of the usual waits; one that is none of them goes to a minute."""
    return DARK_AFTER[(DARK_AFTER.index(now) + 1) % len(DARK_AFTER)] if now in DARK_AFTER else DARK_AFTER[1]


def program(s: Scene, _which: str, _value: str) -> None:
    if s.devices.update(s.device):
        s.tell(s.say("Voy a ponerme al día", "I will get up to date"))


def choose(s: Scene, which: str, _value: str) -> None:
    if which in ("es", "en"):
        s.devices.set(s.device, {"language": which})
        s.language = which


def panel_look(key: str) -> Act:
    """How the panel looks, and Iris with it."""
    def act(s: Scene, which: str, _value: str) -> None:
        s.try_("nix.host", "look.set", {key: which})
    return act


def awake(s: Scene, _which: str, _value: str) -> None:
    on = not s.need("nix.energy", "keep_awake.get", fresh=0).get("awake")
    if s.try_("nix.energy", "keep_awake.set", {"on": on}) is not None and s.need("nix.energy", "keep_awake.get", fresh=0).get("awake") is not on:
        s.tell(s.say("La computadora no lo permitió", "The computer did not allow it"))


SCREENS = {"settings": settings, "account": account, "system": system, "look": look, "language": language, "security": security, "net": net,
           "energy": energy, "iris": iris}
ACTS = {"light": own_setting("light", lambda _s, v: counted(v)), "volume": own_setting("volume", lambda _s, v: counted(v)),
        "dark": own_setting("dark_after", lambda s, _v: next_dark(s.device.settings["dark_after"])),
        "reach": own_setting("reach", lambda s, _v: not s.device.settings["reach"]), "program": program, "language": choose,
        "theme": panel_look("theme"), "backdrop": panel_look("backdrop"), "awake": awake}
SURE = frozenset({"theme", "backdrop", "awake", "program"})
