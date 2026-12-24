"""The page that waits for something slow, or that the person confirms on the computer, and then says how it ended."""

from __future__ import annotations

from .scene import Quiet, Scene


def waits(s: Scene) -> dict:
    now = s.state.waits
    if not now:
        raise Quiet("nothing to wait for")
    if now["ended"] is None:
        view = s.plain(now["name"], "computer", now["waiting"], s.say(f"Si {s.here} te pregunta algo, contéstale allí.", f"If {s.here} asks you something, answer it there."), refresh=3)
        return {**view, "awake": True, "canvas": [*view["canvas"], s.spin()]}
    return s.plain(now["name"], "ui" if now["well"] else "computer", now["ended"], "", [(s.say("Listo", "Done"), "@back")], sound="done" if now["well"] else "error")


SCREENS = {"waits": waits}
ACTS: dict = {}
SURE: frozenset = frozenset()
