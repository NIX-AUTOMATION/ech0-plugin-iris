"""Iris by NIX (Plugin API 4): the whole of Iris, the round device. The device only draws and tells what happens to it
(`nix.iris@1`, through the door, with the person's session). What there is to see comes from here and from the faces of
the other plugins (`nix.faces@1`); how it behaves, and its program, are changed from here too.

This entry point wires the parts: features/glass is what the device talks to, features/screens ECH0's own pages on it,
features/panel the page Iris of ECH0, features/ai_tools the AI's tools; adapters/devices.py is what they share.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ech0_plugin.platform import contracts, live

from .adapters import shipped
from .adapters.devices import Devices
from .adapters.ech0 import Ech0
from .adapters.faces import CONTRACT, VERSION, Faces
from .domain import home
from .domain.cleaner import LANGUAGES
from .features.ai_tools.handler import Tools
from .features.ai_tools.schemas import LINE
from .features.glass.handler import Glass
from .features.panel.handler import Panel
from .features.screens.handler import EVENTS, Screens

FOLDER = Path(__file__).resolve().parents[1]


def setup(ctx):
    devices = Devices(Path(ctx.data_dir) / "devices.json", shipped.firmware(), ctx.log, lambda: live.push(ctx, "nix.iris"))
    faces = Faces(ctx)
    screens = Screens(Ech0(ctx), devices, ctx.log, datetime.now, faces.all)
    glass = Glass(devices, faces, screens, ctx.log, ctx.requester, datetime.now)
    panel = Panel(devices, faces, glass)
    contracts.provide(ctx, contracts.load(FOLDER, "nix.iris", 1), {**glass.table(), **panel.table()})

    # The simple home is a face too: this plugin defines the contract, so it gives one.
    def get(language="es"):
        language = language if language in LANGUAGES else "es"
        return home.view(datetime.now(), faces.all(language), language)

    ctx.provide(CONTRACT, VERSION, {"describe": lambda: {"title": {"es": "Inicio", "en": "Home"}}, "get": get,
                                    "act": lambda do, value="", language="es": None})

    tools = Tools(devices, faces, glass, panel.ask, shipped.guide)
    for name, about, asked, answers, reads in tools.table():
        ctx.add_tool(name, about, asked, answers, read_only=reads)
    ctx.add_instructions(LINE)

    ctx.on_event("FaceChanged", lambda payload=None: glass.changed(payload, ctx.caller()))
    for event in EVENTS:
        ctx.on_event(event, screens.told)
    ctx.on_directory(screens.told)
    ctx.on_stop(devices.stop)
