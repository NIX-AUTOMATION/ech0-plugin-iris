"""Inicio: the menu around the time; under it, the person's day in ECH0, as in the panel."""

from __future__ import annotations

import math

from ...domain.kit import SIDE, Thing
from ...domain.letters import wide
from .activity import line
from .scene import MONTHS, Scene

DAYS = {"es": ("lun", "mar", "mié", "jue", "vie", "sáb", "dom"), "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")}
LETTERS = {"es": "LMXJVSD", "en": "MTWTFSS"}
ASKED_AGAIN = 20.0


def many(n: int, language: str) -> str:
    return f"{n:,}".replace(",", " ") if language == "es" else f"{n:,}"


def _around(s: Scene) -> list[Thing]:
    """What the panel's menu has, each part only where its plugin is."""
    ring = [("agent", 46, "go:chat", "nix.chat"), ("artifacts", 46, "go:artifacts", "nix.artifacts"),
            ("marketplace", 46, "go:store", "nix.marketplace"), ("settings", 36, "go:settings", ""), ("grid", 36, "go:faces", ""),
            ("bell", 36, "go:notices", "nix.notify")]
    ring = [one for one in ring if not one[3] or s.reach.there(one[3])]
    unread = int((s.read("nix.notify", "status") or {}).get("unread") or 0) if s.reach.there("nix.notify") else 0
    things: list[Thing] = []
    for i, (name, size, do, _) in enumerate(ring):
        turn = i * 2 * math.pi / len(ring)
        x, y = round(233 + 176 * math.sin(turn)), round(233 - 176 * math.cos(turn))
        things += [s.glass(x, y, 86, 86, do=do), s.mark(name, x, y, size)]
        if name == "bell" and unread:
            things += [s.box(x + 28, y - 28, 30, 30, "live"), s.text(min(unread, 99), y - 28, 18 if unread < 10 else 15, "badge", x=x + 28)]
    return things


def _figure(s: Scene, y: int, label: str, value: str, note: str) -> list[Thing]:
    return [s.text(label, y - 40, 20, "soft", x=92, align="left"), s.text(value, y, 52, x=90, align="left"),
            s.text(note, y + 38, 20, "soft", x=92, align="left")]


def _day(s: Scene, top: int) -> tuple[list[Thing], int]:
    """The person's day: what ECH0 remembers, what it has, and the last that happened."""
    activity, plugins, artifacts, events = s.reach.together(
        ("nix.memory", "memory.activity", {"days": 7}), ("nix.marketplace", "plugins.list"),
        ("nix.artifacts", "artifacts.list"), ("nix.activity", "list", {"limit": 30}))
    things, y = [s.caption(s.say("Hoy en ECH0", "Today in ECH0"), top + 14)], top + 104
    week = [sum(int(day.get(k) or 0) for k in ("turns", "memories", "tools")) for day in (activity or {}).get("days") or []][-7:]
    most = max(week, default=0)
    if isinstance(activity, dict):
        new = sum(int(day.get("memories") or 0) for day in activity.get("days") or [])
        things += _figure(s, y, s.say("Memorias", "Memories"), many(int(activity.get("memories") or 0), s.language),
                          s.say(f"+{new} esta semana", f"+{new} this week"))
        if most:
            things.append({"type": "line", "thick": 4, "round": True, "color": s.p["ink"],
                           "points": [[292 + i * 90 // (len(week) - 1 or 1), y + 22 - round(n * 44 / most)] for i, n in enumerate(week)]})
        things.append(s.box(233, y, 380, 120, do="go:memory"))
        y += 132
    rows = (plugins or {}).get("plugins") or []
    if rows:
        on = sum(bool(one.get("running")) for one in rows)
        things += [*_figure(s, y, "Plugins", str(on), s.say("activos", "running")), *s.gauge(338, y, on / len(rows), 34, 6),
                   s.box(233, y, 380, 120, do="go:plugins")]
        y += 132
    if isinstance(artifacts, list):
        things += [*_figure(s, y, s.say("Artefactos", "Artifacts"), str(len(artifacts)), s.say("listos para abrir", "ready to open")),
                   s.mark("artifacts", 338, y, 72), s.box(233, y, 380, 120, do="go:artifacts")]
        y += 132
    if most and len(week) == 7:
        things.append(s.caption(s.say("Esta semana", "This week"), y - 44))
        for i, n in enumerate(week):
            h, x = max(4, round(n * 120 / most)), 107 + i * 42
            things += [s.box(x, y + 120 - h / 2, 20, h, "ink", radius=6, **({"opacity": 45} if i < 6 else {})),
                       s.text(LETTERS[s.language][(s.now.weekday() + i + 1) % 7], y + 146, 18, "soft", x=x)]
        y += 214
    today = []
    for event in (events or {}).get("events") or []:
        at = s.when(event.get("time"))
        if at and at.date() == s.now.date() and line(s, event) not in [said for _, said in today] and event.get("source") != "system-events":
            today.append((at, line(s, event)))
    if today:
        things.append(s.caption(s.say("Hoy", "Today"), y - 44))
        y += 20
        for at, said in today[:3]:
            things += [s.text(at.strftime("%H:%M"), y - (s.tall(said, 24, 250, 2) - s.tall("a", 24, 250)) / 2, 20, "soft", x=76, align="left"),
                       s.text(said, y, 24, x=146, align="left", w=250, lines=2)]
            y += 92
        things.append(s.box(233, y - 92 * min(len(today), 3) / 2 - 46, 404, 92 * min(len(today), 3), do="go:activity"))
    return things, y


def home(s: Scene) -> dict:
    here, middle = s.here, []
    while wide(here, 22) > 190:
        here = here[:-2].rstrip() + "…"
    name = wide(here, 22)
    if s.reach.there("nix.orbit"):
        middle = [s.glass(233, 290, name + 62, 46, do="go:computers"), s.box(233 - name / 2 - 7, 290, 11, 11, "live")]
    clock = s.now.strftime("%H:%M") if s.language == "es" else s.now.strftime("%I:%M").lstrip("0")
    month = MONTHS[s.language][s.now.month - 1]
    day, date = DAYS[s.language][s.now.weekday()], f"{s.now.day} {month}" if s.language == "es" else f"{month} {s.now.day}"
    below, y = _day(s, 486)
    moments = {side: do for side, do, needs in (("left", "go:chat", "nix.chat"), ("right", "go:notices", "nix.notify")) if s.reach.there(needs)}
    return s.page("", [*_around(s), s.text(f"{day} {date}", 158, 22, "soft"), s.text(clock, 214, 82), *middle,
                       s.text(here, 290, 22, x=241 if middle else 233), *below],
                  tall=max(y + 60, SIDE), back=None, on=moments,
                  refresh=min(60 - s.now.second - s.now.microsecond / 1e6 + 0.05, ASKED_AGAIN))


def faces(s: Scene) -> dict:
    """What the other plugins put on Iris."""
    rows = [{"mark": "", "title": title, "note": note, "do": f"go:face:{plugin}"} for plugin, title, note in s.faces()]
    name = s.say("Caras", "Faces")
    if not rows:
        return s.plain(name, "grid", s.say("Todavía no hay caras", "No faces yet"),
                       s.say("Pídele a V0 una pantalla para Iris y sale aquí.", "Ask your AI for a screen for Iris and it shows here."))
    return s.list(name, rows, turn="go:faces:", at=int(s.arg or 0))


SCREENS = {"home": home, "faces": faces}
ACTS: dict = {}
SURE: frozenset = frozenset()
