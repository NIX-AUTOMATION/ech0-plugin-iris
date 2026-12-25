"""Home: the menu around the time; under it, the person's day in ECH0, as in the panel."""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from ...domain.glass import SIDE
from ...domain.home import clock, minute_left
from ...domain.kit import Faded, Thing
from ...domain.letters import wide
from ...domain.numbers import bounded
from .activity import line
from .scene import MONTHS, UNREADABLE, Scene, fields

DAYS = {"es": ("lun", "mar", "mié", "jue", "vie", "sáb", "dom"), "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")}
LETTERS = {"es": "LMXJVSD", "en": "MTWTFSS"}
ASKED_AGAIN = 20.0
FIGURE = 132     # how high each figure of the day is
TODAY_MOST = 3


def many(n: int, language: str) -> str:
    return f"{n:,}".replace(",", " ") if language == "es" else f"{n:,}"


def _around(s: Scene) -> list[Thing]:
    """What the panel's menu has, each part only where its plugin is."""
    ring = [("agent", 46, "go:chat", "nix.chat"), ("artifacts", 46, "go:artifacts", "nix.artifacts"),
            ("marketplace", 46, "go:store", "nix.marketplace"), ("settings", 36, "go:settings", ""), ("grid", 36, "go:faces", ""),
            ("bell", 36, "go:notices", "nix.notify")]
    ring = [one for one in ring if not one[3] or s.ech0.there(one[3])]
    unread = round(bounded(fields(s.read("nix.notify", "status")).get("unread"), 0, 99, 0)) if s.ech0.there("nix.notify") else 0
    things: list[Thing] = []
    for i, (name, size, do, _) in enumerate(ring):
        turn = i * 2 * math.pi / len(ring)
        x, y = round(233 + 176 * math.sin(turn)), round(233 - 176 * math.cos(turn))
        things += [s.glass(x, y, 86, 86, do=do), s.mark(name, x, y, size)]
        if name == "bell" and unread:
            things += [s.box(x + 28, y - 28, 30, 30, "live"), s.text(unread, y - 28, 18 if unread < 10 else 15, "badge", x=x + 28)]
    return things


def _figure(s: Scene, y: int, label: str, value: str, note: str) -> list[Thing]:
    return [s.text(label, y - 40, 20, "soft", x=92, align="left"), s.text(value, y, 52, x=90, align="left"),
            s.text(note, y + 38, 20, "soft", x=92, align="left")]


def _memories(s: Scene, activity: dict[str, Any], y: int) -> list[Thing]:
    """How many ECH0 has, and a line of what went on each day of the week."""
    days = activity.get("days") or []
    new = sum(int(day.get("memories") or 0) for day in days)
    things = _figure(s, y, s.say("Memorias", "Memories"), many(int(activity.get("memories") or 0), s.language),
                     s.say(f"+{new} esta semana", f"+{new} this week"))
    week = _week(activity)
    if any(week):
        things.append({"type": "line", "thick": 4, "round": True, "color": s.p["ink"],
                       "points": [[292 + i * 90 // (len(week) - 1 or 1), y + 22 - round(n * 44 / max(week))] for i, n in enumerate(week)]})
    return things


def _week(activity: Mapping[str, Any]) -> list[int]:
    """How much went on each of the last days; today is the last one."""
    return [sum(int(day.get(k) or 0) for k in ("turns", "memories", "tools")) for day in activity.get("days") or []][-7:]


def _bars(s: Scene, week: list[int], y: int) -> list[Thing]:
    things = [s.caption(s.say("Esta semana", "This week"), y - 44)]
    for i, n in enumerate(week):
        fade: Faded = {"opacity": 45} if i < 6 else {}
        h, x = max(4, round(n * 120 / max(week))), 107 + i * 42
        things += [s.box(x, y + 120 - h / 2, 20, h, "ink", radius=6, **fade),
                   s.text(LETTERS[s.language][(s.now.weekday() + i + 1) % 7], y + 146, 18, "soft", x=x)]
    return things


def _today(s: Scene, events: list[dict[str, Any]]) -> list[tuple[datetime, str]]:
    """The last things that happened today, each one once."""
    today: dict[str, datetime] = {}
    for event in events:
        at = s.when(event.get("time"))
        if at and at.date() == s.now.date() and event.get("source") != "system-events":
            today.setdefault(line(s, event), at)
    return [(at, said) for said, at in today.items()][:TODAY_MOST]


def _day(s: Scene, top: int) -> tuple[list[Thing], int]:
    """The person's day: what ECH0 remembers, what it has, and the last that happened; and where it ends."""
    activity, plugins, artifacts, events = s.ech0.together(
        ("nix.memory", "memory.activity", {"days": 7}), ("nix.marketplace", "plugins.list"),
        ("nix.artifacts", "artifacts.list"), ("nix.activity", "list", {"limit": 30}))
    things, y = [s.caption(s.say("Hoy en ECH0", "Today in ECH0"), top + 14)], top + 104
    figures: list[tuple[list[Thing], str]] = []
    rows, week = fields(plugins).get("plugins") or [], _week(fields(activity))
    if isinstance(activity, dict):
        figures.append((_memories(s, activity, y), "go:memory"))
    if rows:
        on, at = sum(bool(one.get("running")) for one in rows), y + len(figures) * FIGURE
        figures.append(([*_figure(s, at, "Plugins", str(on), s.say("activos", "running")), *s.gauge(338, at, on / len(rows), 34, 6)], "go:plugins"))
    if isinstance(artifacts, list):
        at = y + len(figures) * FIGURE
        figures.append(([*_figure(s, at, s.say("Artefactos", "Artifacts"), str(len(artifacts)), s.say("listos para abrir", "ready to open")),
                         s.mark("artifacts", 338, at, 72)], "go:artifacts"))
    for figure, do in figures:
        things += [*figure, s.box(233, y, 380, 120, do=do)]
        y += FIGURE
    if any(week) and len(week) == 7:
        things += _bars(s, week, y)
        y += 214
    today = _today(s, fields(events).get("events") or [])
    if today:
        things.append(s.caption(s.say("Hoy", "Today"), y - 44))
        y += 20
        for moment, said in today:
            things += [s.text(moment.strftime("%H:%M"), y - (s.tall(said, 24, 250, 2) - s.tall("a", 24, 250)) / 2, 20, "soft", x=76, align="left"),
                       s.text(said, y, 24, x=146, align="left", w=250, lines=2)]
            y += 92
        things.append(s.box(233, y - 92 * len(today) / 2 - 46, 404, 92 * len(today), do="go:activity"))
    return things, y


def home(s: Scene) -> dict:
    here, middle = s.here, []
    while wide(here, 22) > 190:
        here = here[:-2].rstrip() + "…"  # one letter less each time
    name = wide(here, 22)
    if s.ech0.there("nix.orbit"):
        middle = [s.glass(233, 290, name + 62, 46, do="go:computers"), s.box(233 - name / 2 - 7, 290, 11, 11, "live")]
    month = MONTHS[s.language][s.now.month - 1]
    day, date = DAYS[s.language][s.now.weekday()], f"{s.now.day} {month}" if s.language == "es" else f"{month} {s.now.day}"
    try:
        below, y = _day(s, 486)
    except UNREADABLE as err:  # the menu is the way to everything: it is there whatever the day's parts answer
        s.log.warning(f"the day in ECH0 could not be drawn on Iris: {type(err).__name__}")
        below, y = [], 0
    moments = {side: do for side, do, needs in (("left", "go:chat", "nix.chat"), ("right", "go:notices", "nix.notify")) if s.ech0.there(needs)}
    return s.page("", [*_around(s), s.text(f"{day} {date}", 158, 22, "soft"), s.text(clock(s.now, s.language), 214, 82), *middle,
                       s.text(here, 290, 22, x=241 if middle else 233), *below],
                  tall=max(y + 60, SIDE), back=None, on=moments,
                  refresh=min(minute_left(s.now), ASKED_AGAIN))


def faces(s: Scene) -> dict:
    """What the other plugins put on Iris."""
    rows = [{"mark": "", "title": title, "note": note, "do": f"go:face:{plugin}"} for plugin, title, note in s.faces()]
    name = s.say("Caras", "Faces")
    if not rows:
        return s.plain(name, "grid", s.say("Todavía no hay caras", "No faces yet"),
                       s.say("Pídele a tu IA una cara para Iris y sale aquí.", "Ask your AI for a face for Iris and it shows here."))
    return s.list(name, rows, turn="go:faces:", at=s.sheet)


SCREENS = {"home": home, "faces": faces}
ACTS: dict = {}
SURE: frozenset = frozenset()
