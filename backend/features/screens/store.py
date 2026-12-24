"""Marketplace and Plugins (nix.marketplace@1): what there is, what the person has, and each one's page. Installing goes
as in the panel: what it asks first, then the person's own touch, and the computer's question where it asks one."""

from __future__ import annotations

from typing import Any

from ech0_plugin import errors

from .asks import wanted
from .marks import PAGES, of_plugin
from .scene import LONG_S, Quiet, Scene

STORE = "nix.marketplace"


def owned(s: Scene) -> list[dict[str, Any]]:
    """The plugins of this ECH0, by their title."""
    rows = [one for one in s.need(STORE, "plugins.list").get("plugins") or [] if one.get("name") and one.get("state") != "shadowed"]
    return sorted(rows, key=lambda one: titled(s, one).casefold())


def titled(s: Scene, one: dict[str, Any]) -> str:
    return s.words(one.get("title"), str(one.get("name") or ""))


def maker(s: Scene, one: dict[str, Any]) -> str:
    name = str(one.get("author_name") or one.get("author") or "")
    return s.say(f"Por {name.upper() if name == 'nix' else name}", f"By {name.upper() if name == 'nix' else name}") if name else ""


def news(s: Scene) -> dict[str, str]:
    """What has a newer version, by its name."""
    found = s.read(STORE, "packages.updates", fresh=60.0)
    return {str(one["name"]): str(one.get("available") or "") for one in found or [] if isinstance(one, dict) and one.get("name")}


def store(s: Scene) -> dict:
    only, name = s.note("only", "all"), "Marketplace"
    head = [s.mark("marketplace", 233, 126, 72), s.glass(118, 132, 62, 62, do="find", ask=s.say("Buscar un plugin", "Find a plugin")),
            s.mark("search", 118, 132, 28), s.glass(348, 132, 62, 62, do="go:plugins"), s.mark("sync", 348, 132, 28),
            s.text(s.say("Crea, comparte y expande", "Create, share and extend"), 194, 22, "soft"),
            *s.tabs([("all", s.say("Explorar", "Explore")), ("mine", s.say("Instalados", "Installed"))], 252, only, "only", 324)]
    if only == "mine":
        rows, newer = [], news(s)
        for one in owned(s):
            new = newer.get(one["name"])
            rows.append({"mark": of_plugin(one["name"]), "title": titled(s, one), "do": f"go:package:{one['name']}",
                         "note": s.say(f"Nueva: {new}", f"New: {new}") if new else one.get("version") or "", "end": "live" if new else "check"})
        rows.sort(key=lambda row: row["end"] != "live")
    else:
        found = s.read(STORE, "catalog.list", {"type": "plugin"}, fresh=60.0)
        if found is None:
            return s.page(name, [*head, s.text(s.say("El Marketplace no contesta ahora", "The Marketplace does not answer now"), 336, 24, "soft", w=300)],
                          tall=467, refresh=20)
        rows = [card(s, one) for one in found.get("items") or []]
    return s.list(name, rows, begin=344, head=head, turn="go:store:", at=s.sheet, refresh=60)


def card(s: Scene, one: dict[str, Any]) -> dict[str, Any]:
    return {"mark": of_plugin(str(one.get("name"))), "title": titled(s, one), "do": f"go:package:{one['name']}",
            "note": s.say("Instalado", "Installed") if one.get("installed") else maker(s, one), "end": "check" if one.get("installed") else "plus"}


def found(s: Scene) -> dict:
    sought = s.note("sought", "")
    answer = s.read(STORE, "catalog.list", {"q": sought, "type": "plugin"}, fresh=60.0)
    rows = [card(s, one) for one in (answer or {}).get("items") or []]
    if not rows:
        return s.plain("Marketplace", "marketplace", s.say(f"Nada con «{sought}»", f"Nothing with “{sought}”"), s.say("Prueba con otra palabra.", "Try another word."),
                       [(s.say("Buscar", "Search"), "find", {"ask": s.say("Buscar un plugin", "Find a plugin")})])
    return s.list(f"«{sought[:16]}»", rows, turn="go:found:", at=s.sheet)


def plugins(s: Scene) -> dict:
    """The panel's own list: what runs and what is off."""
    newer = news(s)
    rows = [{"mark": of_plugin(one["name"]), "title": titled(s, one), "do": f"go:package:{one['name']}",
             "note": s.say(f"Nueva: {newer[one['name']]}", f"New: {newer[one['name']]}") if one["name"] in newer else state(s, one),
             "end": "live" if one.get("running") else "quiet"} for one in owned(s)]
    foot = [(s.say("Actualizar todo", "Update all"), "update_all")] if newer else []
    return s.list("Plugins", rows, turn="go:plugins:", at=s.sheet, foot=foot, refresh=15)


def state(s: Scene, one: dict[str, Any]) -> str:
    if one.get("running"):
        return s.say("Encendido", "On")
    if one.get("held") or one.get("revoked"):
        return s.say("Detenido por ECH0", "Held by ECH0")
    return s.say("Apagado", "Off") if one.get("stopped") else s.say("No está corriendo", "Not running")


def package(s: Scene) -> dict:
    mine = next((one for one in owned(s) if one["name"] == s.arg), None)
    listed = mine or (s.read(STORE, "listing.get", {"name": s.arg}, fresh=60.0) or {})
    listed = listed.get("listing", listed) if isinstance(listed, dict) else {}
    if not listed.get("name") and not mine:
        raise Quiet("no such package")
    about = s.words(listed.get("summary"))
    n = s.tall(about, 24, 330, 6)
    y = 240 + n / 2
    sign = of_plugin(s.arg)
    letter = [s.mark(sign, 233, 120, 72)] if sign else [s.box(233, 120, 72, 72, line=s.p["ink"], thick=1, opacity=40, radius=20),
                                                       s.text(titled(s, listed)[:1].upper(), 120, 36, x=233)]
    things = [*letter, s.text(titled(s, listed), 186, 30, w=340, lines=1),
              s.text(" · ".join(x for x in (maker(s, listed), str(listed.get("version") or "")) if x), 219, 20, "quiet"),
              s.text(about, y, 24, "soft", w=330, lines=6)]
    begin = y + n / 2 + 60
    if not mine:
        price = listed.get("price") if isinstance(listed.get("price"), dict) else {}
        if price.get("model", "free") == "free":
            things += s.pill(s.say("Instalar", "Install"), begin, 260, f"ask_install:{s.arg}", True)
        else:
            things.append(s.text(s.say("Es de pago: se compra en la computadora", "It is paid: it is bought on the computer"), begin, 22, "quiet", w=300))
        return s.page("Marketplace", things, tall=begin + 100)
    new = news(s).get(s.arg)
    if new:
        things += s.pill(s.say(f"Actualizar a {new}", f"Update to {new}"), begin, 300, f"ask_update:{s.arg}", True)
        begin += 78
    if s.arg not in ("iris", "gateway", "nix-marketplace", "nix-sign-in"):  # without these, Iris or the way in is gone
        things += [s.glass(233, begin, 300, 66, do=f"power:{s.arg}"), s.text(state(s, mine), begin, 26, x=112, align="left", w=190, lines=1),
                   *s.toggle(338, begin, bool(mine.get("running")))]
        begin += 78
    if PAGES.get(s.arg) and mine.get("running"):
        things += s.pill(s.say("Abrir", "Open"), begin, 200, f"go:{PAGES[s.arg]}")
        begin += 78
    return s.page("Plugins", things, tall=begin + 20, refresh=15)


def confirm(s: Scene) -> dict:
    """What is asked before installing: who made it and what it may do. The store has already checked that it is genuine."""
    asked = s.note("confirmation") or {}
    if not asked:
        raise Quiet("nothing to confirm")
    name, update = titled(s, asked), asked.get("previous")
    if asked.get("refusal"):
        return s.plain("Marketplace", "marketplace", name, s.say("No se puede instalar desde aquí. Mira por qué en la computadora.",
                                                               "It cannot be installed from here. See why on the computer."), [("OK", "@back")])
    who = s.say("Revisado por NIX", "Reviewed by NIX") if asked.get("verified") else s.say("Sin verificar por NIX: bajo tu propio riesgo",
                                                                                         "Not verified by NIX: at your own risk")
    already = s.say("Ya tenías esto abierto: instálalo o cancélalo.", "You already had this open: install it or cancel it.")
    full = s.say("Corre dentro de ECH0 y puede leer y cambiar todo en esta computadora.", "It runs inside ECH0 and can read and change everything on this computer.")
    over = s.say("Reemplaza la copia hecha en esta computadora, que se guarda aparte.", "It replaces the copy made on this computer, which is kept aside.")
    asks = [f"• {wanted(s, one)}" for one in asked.get("asks") or []]
    words = "\n".join([*([already] if asked.get("waiting") else []), f"{asked.get('version')} · {maker(s, asked)}", who,
                       *([full] if asked.get("full") else []), *([over] if asked.get("over_made_here") else []), *asks])
    if asked.get("takes") or not s.fits(words):  # nobody says yes here to what they cannot read whole
        return s.plain("Marketplace", "marketplace", name, s.say("Iris no puede mostrar todo lo que pide: confírmalo en la computadora.",
                                                               "Iris cannot show all it asks for: confirm it on the computer."),
                       [(s.say("Cancelar", "Cancel"), "cancel_install")])
    return s.plain("Marketplace", of_plugin(str(asked.get("name"))) or "marketplace", name, words,
                   [(s.say("Actualizar", "Update") if update else s.say("Instalar", "Install"), "install"), (s.say("Cancelar", "Cancel"), "cancel_install")])


def close(s: Scene) -> None:
    """What was asked and never answered: the store keeps one question open, and shows it again before any other."""
    asked = s.state.notes.pop("confirmation", None)
    if asked:
        s.try_(STORE, "packages.cancel", {"token": asked["token"]})


def ask_install(s: Scene, which: str, _value: str, operation: str = "packages.confirm") -> None:
    close(s)
    try:
        found = s.do(STORE, operation, {"link": f"ech0://install?name={which}"} if operation == "packages.confirm" else {"name": which}, timeout=60.0)
    except errors.CallError as err:
        s.failed(operation, err)
        return
    asked = (found or {}).get("confirmation")
    if asked:
        s.state.notes["confirmation"] = asked
        s.go("confirm")


def install(s: Scene, _which: str, _value: str) -> None:
    asked = s.state.notes.pop("confirmation", None)
    if not asked:
        s.back()
        return
    name, update = titled(s, asked), asked.get("previous")
    s.back()
    s.later("Marketplace", name, s.say(f"{name}: actualizado", f"{name}: updated") if update else s.say(f"{name}: instalado", f"{name}: installed"),
            lambda t: t.do_here(STORE, "packages.install", {"token": asked["token"], "name": asked["name"], "grant": []}, timeout=LONG_S))


def cancel(s: Scene, _which: str, _value: str) -> None:
    close(s)
    s.back()


def power(s: Scene, which: str, _value: str) -> None:
    on = next((bool(one.get("running")) for one in owned(s) if one["name"] == which), False)
    try:
        s.do_here(STORE, "packages.stop" if on else "packages.start", {"name": which})
        s.tell(s.say("Apagado", "Off") if on else s.say("Encendido", "On"))
    except errors.CallError as err:
        s.failed("power", err)


def update_all(s: Scene, _which: str, _value: str) -> None:
    def work(t: Scene) -> str:
        found = t.do_here(STORE, "packages.update_all", {"lang": t.language}, timeout=LONG_S) or {}
        if found.get("online") is False:
            raise errors.Unavailable("the store does not answer")
        done, wait = len(found.get("updated") or []), len(found.get("waiting") or [])
        words = t.say(f"Actualizados: {done}", f"Updated: {done}") if done or wait else t.say("Todo está al día", "Everything is up to date")
        return words + (t.say(f". Esperan tu sí en la computadora: {wait}", f". Waiting for your yes on the computer: {wait}") if wait else "")
    s.later("Plugins", s.say("Actualizando", "Updating"), "", work)


def only(s: Scene, which: str, _value: str) -> None:
    s.state.notes["only"] = "mine" if which == "mine" else "all"
    s.place.arg = ""


def find(s: Scene, _which: str, value: str) -> None:
    if value.strip():
        s.state.notes["sought"] = " ".join(value.split())[:40]
        s.go("found", instead=s.place.name == "found")


SCREENS = {"store": store, "found": found, "plugins": plugins, "package": package, "confirm": confirm}
ACTS = {"only": only, "find": find, "ask_install": ask_install, "ask_update": lambda s, w, v: ask_install(s, w, v, "packages.confirm_update"),
        "install": install, "cancel_install": cancel, "power": power, "update_all": update_all}
SURE = frozenset({"ask_install", "ask_update", "install", "cancel_install", "power", "update_all"})
