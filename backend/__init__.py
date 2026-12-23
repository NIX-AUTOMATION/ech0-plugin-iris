"""Iris by NIX (Plugin API 4): the whole of Iris, the round device. The device only draws and tells what happens to it
(`nix.iris@1`, through the door, with the person's session). What there is to see comes from here and from the faces of
the other plugins (`nix.faces@1`); how it behaves, and its program, are changed from here too.

features/window.py is what the device talks to, features/screens/ ECH0's own screens on it, features/panel.py the page
«Iris» of ECH0, features/making.py the AI's tools, features/devices.py what they share, domain/ the rules.
"""

from __future__ import annotations

from pathlib import Path

from ech0_plugin.platform import contracts, live

from .domain import home
from .features import making
from .features.devices import Devices
from .features.panel import Panel
from .features.screens import EVENTS
from .features.window import FACES, VERSION, Window

FOLDER = Path(__file__).resolve().parents[1]


def setup(ctx):
    devices = Devices(ctx.data_dir, ctx.log, lambda: live.push(ctx, "nix.iris"))
    window = Window(ctx, devices)
    table = {**window.table(), **Panel(devices, window).table()}
    contracts.provide(ctx, contracts.load(FOLDER, "nix.iris", 1), table)
    # The home is a face too: this plugin defines the contract, so it gives one.
    ctx.provide(FACES, VERSION, {
        "describe": lambda: {"title": {"es": "Inicio", "en": "Home"}},
        "get": lambda language="es": home.view(window.now(), window.faces(language), language),
        "act": lambda do, value="", language="es": None,
    })
    making.add(ctx, window, devices)
    ctx.on_event("FaceChanged", window.told)
    for event in EVENTS:
        ctx.on_event(event, window.screens.told)
    ctx.on_directory(window.screens.told)
    ctx.on_stop(devices.stop)
