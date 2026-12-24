"""How the device behaves, kept in ECH0 and carried to the device: light, when it goes dark, volume, language."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from .numbers import bounded, is_number

# `home`: the plugin whose face Iris starts on ("" is Iris's own home). `reach`: it listens with the screen dark too.
# `language` own: the one chosen on the device.
USUAL: dict[str, Any] = {"light": 80, "dark_after": 60, "volume": 60, "language": "own", "reach": False, "home": ""}
BOUNDS = {"light": (5, 100), "dark_after": (0, 3600), "volume": (0, 100)}  # dark_after 0: never by itself
DARK_LEAST = 10


def settle(kept: object) -> dict[str, Any]:
    """The settings to use from what a file or a person gives: what is not right stays as usual."""
    out = dict(USUAL)
    for key, value in (kept.items() if isinstance(kept, Mapping) else ()):
        if (key in BOUNDS and is_number(value)) or (key == "reach" and isinstance(value, bool)) \
                or (key == "language" and value in ("own", "es", "en")) or (key == "home" and isinstance(value, str) and len(value) <= 64):
            out[key] = round(bounded(value, *BOUNDS[key], USUAL[key])) if key in BOUNDS else value
    if 0 < out["dark_after"] < DARK_LEAST:
        out["dark_after"] = DARK_LEAST
    return out


def carried(settings: Mapping[str, Any]) -> dict[str, Any]:
    """What the device keeps of them, under a short name (`kept`): it says which ones it has."""
    own = {key: settings[key] for key in ("light", "dark_after", "volume", "reach")}
    if settings["language"] != "own":
        own["language"] = settings["language"]
    return {"kept": hashlib.sha256(json.dumps(own, sort_keys=True).encode()).hexdigest()[:12], **own}
