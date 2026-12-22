"""Iris by NIX (Plugin API 4): the interface of Iris, the round device. The device only draws and tells what is touched
(`nix.iris@1`, through the door, with the person's session); what there is to see comes from here and from the faces of
the other plugins (`nix.faces@1`). Changing one of them changes Iris, with no new program in the device.

features/window.py is the contract the device talks to, features/making.py the AI's two tools, domain/ the rules.
"""

from __future__ import annotations

from .domain import home
from .features import making
from .features.window import FACES, VERSION, Window


def setup(ctx):
    window = Window(ctx)
    ctx.provide("nix.iris", 1, window.table())
    # The home is a face too: this plugin defines the contract, so it gives one.
    ctx.provide(FACES, VERSION, {
        "describe": lambda: {"title": {"es": "Inicio", "en": "Home"}},
        "get": lambda language="es": home.view(window.now(), window.faces(language), language),
        "act": lambda do, value="", language="es": None,
    })
    making.add(ctx, window)
    ctx.on_event("FaceChanged", window.tell)
    ctx.on_directory(window.tell)
    ctx.on_stop(window.stop)
