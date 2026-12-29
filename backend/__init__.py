"""Iris by NIX (Plugin API 4): the whole of Iris, the round device. The device only draws and tells what happens to it
(`nix.iris@1`, through the door, with the person's session). What there is to see comes from here and from the faces of
the other plugins (`nix.faces@1`); how it behaves, and its program, are changed from here too.

features/window is what the device talks to, features/screens ECH0's own screens on it, features/panel the page «Iris»
of ECH0, features/asking one thing asked of a device, features/making the AI's tools; none imports another. domain/ is
the rules, ports/ what the features need from outside and adapters/ how it is reached: the devices and their file, the
rest of ECH0 for its own screens, the other plugins' faces and who asks. This setup is the only place that reads `ctx`
and wires them.
"""

from __future__ import annotations

from pathlib import Path

from ech0_plugin.platform import contracts, live

from .adapters.ctx_faces import CtxDoor, CtxFaces
from .adapters.device_file import DeviceFile
from .adapters.devices import Devices
from .adapters.reach import Reach
from .domain import home
from .features.asking.handler import Asking
from .features.making import handler as making
from .features.panel.handler import Panel
from .features.screens import EVENTS, Screens
from .features.window.handler import Window
from .ports import FACES, VERSION

FOLDER = Path(__file__).resolve().parents[1]


def setup(ctx):
    devices = Devices(DeviceFile(ctx.data_dir), ctx.log, lambda: live.push(ctx, "nix.iris"))
    faces, reach = CtxFaces(ctx), Reach(ctx)
    window = Window(faces, CtxDoor(ctx), devices, ctx.log,
                    lambda glass: Screens(reach, devices, lambda: glass.now(), glass.faces, ctx.log))
    asking = Asking(devices, window.screens.home)
    table = {**window.table(), **Panel(devices, window, asking.ask).table()}
    contracts.provide(ctx, contracts.load(FOLDER, "nix.iris", 1), table)
    # The home is a face too: this plugin defines the contract, so it gives one.
    ctx.provide(FACES, VERSION, {
        "describe": lambda: {"title": {"es": "Inicio", "en": "Home"}},
        "get": lambda language="es": home.view(window.now(), window.faces(language), language),
        "act": lambda do, value="", language="es": None,
    })
    for name, description, schema, handler, read_only in making.tools(faces, window, devices, asking.ask):
        if read_only:
            ctx.add_tool(name, description, schema, handler, read_only=True)
        else:
            ctx.add_tool(name, description, schema, handler)
    ctx.add_instructions(making.LINE)
    ctx.on_event("FaceChanged", window.told)
    for event in EVENTS:
        ctx.on_event(event, window.screens.told)
    ctx.on_directory(window.screens.told)
    ctx.on_stop(devices.stop)
