"""What the computer gives ECH0 (nix.permissions@1): the microphone, the camera and the rest."""

from __future__ import annotations

from ech0_plugin import errors

from .scene import Scene

NEEDS = {"granted": ("Dado", "Given"), "missing": ("Falta", "Missing"), "denied": ("Falta", "Missing"), "unknown": ("Sin preguntar", "Not asked")}
SIGNS = {"mic": "mic", "microphone": "mic", "camera": "iris", "screen": "computer-screen", "accessibility": "pointer", "calendar": "clock",
         "contacts": "people", "photos": "palette", "location": "globe", "notifications": "bell", "network": "wifi", "input": "keyboard"}


def _name(s: Scene, one: dict) -> str:
    """The permission as the person reads it. An older accesos gives only `title`, in English."""
    return s.words(one.get("name") or one.get("title"), str(one.get("id") or ""))


def permits(s: Scene) -> dict:
    """What the computer gives ECH0; asking for one opens the system's own question there."""
    found = [one for one in s.need("nix.permissions", "capabilities.list", fresh=5.0) if one.get("state") != "not_applicable"]
    rows = []
    for one in sorted(found, key=lambda one: one.get("state") == "granted"):
        given, sign = one.get("state") == "granted", next((sign for key, sign in SIGNS.items() if key in str(one.get("id"))), "permissions")
        rows.append({"mark": sign, "title": _name(s, one), "note": s.say(*NEEDS.get(str(one.get("state")), ("", ""))),
                     "end": "check" if given else "warn", **({} if given or one.get("action") in (None, "none") else {"do": f"permit:{one['id']}"})})
    return s.list(s.say("Permisos", "Permissions"), rows, turn="go:permits:", at=s.sheet, refresh=10)


def permit(s: Scene, which: str, _value: str) -> None:
    one = next((one for one in s.need("nix.permissions", "capabilities.list") if one.get("id") == which), {})
    title = _name(s, one) or which
    try:
        s.do_here("nix.permissions", "capabilities.act", {"id": which})
        s.tell(s.say(f"Mira en {s.here}", f"Look at {s.here}"))
    except errors.CallError as err:
        s.failed(title, err)


SCREENS = {"permits": permits}
ACTS = {"permit": permit}
SURE = frozenset(ACTS)
