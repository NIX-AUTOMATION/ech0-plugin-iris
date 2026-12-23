"""What Iris's own screens are made of: the panel's rows, pills, marks and pages, on a round glass. Each function gives
the things of a canvas (canvas.py); `Kit.page` puts them on the panel's background, under the name of the page."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from . import paint
from .letters import high, lines, parts, wide

SIDE = 466
WORDS_MOST = 2600  # of what a page says: it has 6000 letters and 4000 points in all
ROWS_MOST = 10  # of one page of a list: a canvas has 80 things
NIGHT = {"ink": "#f4f3f1", "soft": "#c0beba", "quiet": "#a5a3a0", "live": "#86cfae", "warn": "#eeb28f", "bad": "#e48b78",
         "on": "#131312", "glass": 11, "edge": 22, "badge": "#10231a", "track": "#292829"}
DAY = {"ink": "#1a1a1a", "soft": "#4c4a47", "quiet": "#5a5854", "live": "#2f7d5a", "warn": "#b4501a", "bad": "#ad3e2d",
       "on": "#ffffff", "glass": 8, "edge": 22, "badge": "#ffffff", "track": "#c9c9c9"}
Thing = dict[str, Any]
Row = Mapping[str, Any]


class Kit:
    def __init__(self, language: str = "es", backdrop: str = "arena", day: bool = False) -> None:
        self.language = language if language in ("es", "en") else "es"
        self.backdrop = backdrop if backdrop in paint.BACKDROPS else "arena"
        self.day = day
        self.p: dict[str, Any] = DAY if day else NIGHT
        self.told = ""  # a word at the foot, for a moment

    def say(self, es: str, en: str) -> str:
        return en if self.language == "en" else es

    def words(self, both: object, usual: str = "") -> str:
        """Text as ECH0's plugins give it: a string, or one per language."""
        if isinstance(both, Mapping):
            both = both.get(self.language) or both.get("es") or both.get("en")
        return both if isinstance(both, str) and both else usual

    # ---- pieces --------------------------------------------------------------------------------------------------------

    def text(self, words: object, y: int, size: int = 26, color: str = "ink", **more: Any) -> Thing:
        """`h` lines of it are what `lines` allows; its middle is `y`."""
        return {"type": "text", "text": str(words), "y": round(y), "size": size, "color": self.p.get(color, color),
                **({"weight": "light"} if size > 40 else {}), **more}

    def box(self, x: int, y: int, w: int, h: int, fill: str | None = None, **more: Any) -> Thing:
        return {"type": "box", "x": round(x), "y": round(y), "w": round(w), "h": round(h), "radius": round(min(w, h)) // 2,
                **({"fill": self.p.get(fill, fill)} if fill else {}), **more}

    def glass(self, x: int, y: int, w: int, h: int, **more: Any) -> Thing:
        return self.box(x, y, w, h, "ink", **{"opacity": self.p["glass"], **more})

    def mark(self, name: str, x: int, y: int, size: object = 28, color: str = "ink", **more: Any) -> Thing:
        name = name if paint.drawn(name, size) else "plugin-maker"
        return {"type": "image", "png": paint.icon(name, size, self.p.get(color, color)), "x": round(x), "y": round(y), **more}

    def pill(self, words: str, y: int, w: int, do: str, strong: bool = False, x: int = 233, **more: Any) -> list[Thing]:
        shape = self.box(x, y, w, 66, "ink", do=do, **more) if strong else self.glass(x, y, w, 66, do=do, **more)
        return [shape, self.text(words, y, 26, "on" if strong else "ink", x=x)]

    def toggle(self, x: int, y: int, on: bool) -> list[Thing]:
        return [self.box(x, y, 54, 30, "live") if on else self.box(x, y, 54, 30, "ink", opacity=22),
                self.box(x + (12 if on else -12), y, 22, 22, "#ffffff" if on else "ink")]

    def spin(self) -> Thing:
        return {"type": "arc", "r": 231, "thick": 5, "color": self.p["ink"], "round": True, "fixed": True, "move": [
            {"what": "from", "from": 0, "to": 360, "ms": 1300, "repeat": True},
            {"what": "to", "from": 70, "to": 430, "ms": 1300, "repeat": True}]}

    def caption(self, words: str, y: int) -> Thing:
        return self.text(words.upper(), y, 17, "soft", space=3)

    def tall(self, words: str, size: int, room: int, most: int = 99) -> int:
        """How high the words are when they break in `room`."""
        return min(lines(words, size, room), most) * high(size)

    # ---- a line of a list ----------------------------------------------------------------------------------------------

    def sign(self, y: int, row: Row) -> list[Thing]:
        """Its mark in its thin frame; the first letter of what has none that Iris can draw."""
        fade = {"opacity": 45} if row.get("dim") else {}
        if row.get("mark") and paint.drawn(row["mark"], "row"):
            return [self.mark(row["mark"], 96, y, "row", **fade)]
        letter = next((c for c in str(row.get("title") or "") if c.isalnum()), "·").upper()
        return [self.box(96, y, 52, 52, line=self.p["ink"], thick=1, opacity=self.p["edge"], radius=14),
                self.text(letter, y, 26, x=96, **fade)]

    def end(self, y: int, row: Row) -> list[Thing]:
        end = row.get("end")
        if row.get("on") is not None:
            return self.toggle(382, y, bool(row["on"]))
        if end in ("check", "plus"):
            return [self.mark(end, 382, y, 28)]
        return [self.box(384, y, 11, 11, end)] if end else []

    def touch(self, y: int, row: Row, h: int = 80) -> list[Thing]:
        """What makes the whole line answer to the finger."""
        return [self.box(233, y, 404, h, do=row["do"], **({"ask": row["ask"]} if row.get("ask") else {}))] if row.get("do") else []

    def row(self, y: int, row: Row) -> list[Thing]:
        """{mark, title, note, do, end, on, dim, ask, lines}: as in the panel, its mark, its name, a note under it and what it
        has at its end (`on`: a switch; `end`: check, plus, or the colour of a dot)."""
        room = 214 if row.get("on") is not None else 232 if row.get("end") else 262
        fade = {"opacity": 45} if row.get("dim") else {}
        note, most = row.get("note"), row.get("lines", 1)
        side = {"x": 136, "align": "left", "w": room}
        return [*self.touch(y, row), *self.sign(y, row),
                self.text(row["title"], y - 14 if note else y, 24 if most > 1 else 26, **side, lines=most, **fade),
                *([self.text(note, y + 17, 20, "soft", **side, lines=1)] if note else []), *self.end(y, row)]

    def rows(self, rows: Sequence[Row], begin: int = 128, step: int = 86) -> list[Thing]:
        return [thing for i, row in enumerate(rows) for thing in self.row(begin + i * step, row)]

    def story(self, y: int, row: Row) -> list[Thing]:
        """The same with a line over it: who and when, then what in two lines."""
        side = {"x": 136, "align": "left", "w": 232}
        return [*self.touch(y, row, 100), *self.sign(y, row), self.text(row["over"], y - 32, 19, "soft", **side, lines=1),
                self.text(row["title"], y + 12, 24, **side, lines=2), *self.end(y, row)]

    # ---- pages ---------------------------------------------------------------------------------------------------------

    def page(self, name: str, things: Sequence[Thing], *, tall: int = SIDE, foot: bool = False, top: str = "top",
             still: Sequence[Thing] = (), **more: Any) -> dict[str, Any]:
        """The background, which stays, the page's things, and its name on top: what is long goes under the name
        (`top="deep"`: and under a line below it)."""
        tall = max(SIDE, round(tall))
        long = tall > SIDE

        def back(part: str) -> Thing:
            begin, over, _ = paint.PARTS[part]
            return {"type": "image", "png": paint.ground(self.backdrop, self.day, part), "y": (begin + over) // 2, "fixed": True}

        told: list[Thing] = []
        if self.told:
            room = min(320, wide(self.told, 20) + 48)
            told = [self.box(233, 404, room, 46, "ink", fixed=True), self.text(self.told, 404, 20, "on", fixed=True, w=300, lines=1)]
        view = {"background": paint.base(self.backdrop, self.day), "back": "@back", **({"title": name} if name else {}),
                **({"tall": tall} if long else {}), **more,
                "canvas": [back("all"), *things, *([back(top)] if long and name else []), *([back("foot")] if foot else []),
                           *([self.text("‹  " + name.upper(), 46, 18, space=3, fixed=True, do="@back")] if name else []),
                           *({**one, "fixed": True} for one in still), *told]}
        return {key: value for key, value in view.items() if value is not None}

    def list(self, name: str, rows: Sequence[Row], *, begin: int = 0, head: Sequence[Thing] = (), story: bool = False,
             turn: str = "", at: int = 0, foot: Sequence[tuple[str, str]] = (), most: int = 0, **more: Any) -> dict[str, Any]:
        """A page of lines. A short one is in the middle of the glass; a long one in pages of ten (`most`): `turn` is the `do` of
        another page of it, without its number, and `at` the one that shows. `foot`: pills under them, (words, do)."""
        most = most or (ROWS_MOST if not story else 9)
        pages = max((len(rows) + most - 1) // most, 1)
        at = min(max(at, 0), pages - 1)
        shown = list(rows[at * most:(at + 1) * most]) if turn else list(rows[:most])
        step = 112 if story else 86
        middle = {1: 233, 2: 190, 3: 180}.get(len(shown), 128) if pages == 1 and not foot else 128
        begin = begin or (138 if story else middle)
        things = [*head, *(t for i, row in enumerate(shown) for t in (self.story if story else self.row)(begin + i * step, row))]
        y = begin + len(shown) * step + (6 if story else 0)
        pills = [*([(self.say("Los anteriores", "The ones before"), f"{turn}{at - 1}")] if at else []),
                 *([(self.say("Más", "More"), f"{turn}{at + 1}")] if at < pages - 1 and turn else []), *foot]
        for i, (words, do) in enumerate(pills):
            things += self.pill(words, y + i * 78, max(200, wide(words, 26) + 70), do)
        return self.page(name, things, tall=y + len(pills) * 78 + (30 if pills else 52) if y + len(pills) * 78 > 420 else SIDE, **more)

    def plain(self, name: str, sign: str, title: str, words: str = "", does: Sequence[tuple[Any, ...]] = (), **more: Any) -> dict[str, Any]:
        """A page that says one thing: its mark, its name, its words and what can be done, (words, do[, more])."""
        t = self.tall(title, 30, 340, 4)
        y = 176 + t / 2
        z = y + t / 2 + 12
        things = [self.mark(sign, 233, 122, 72), self.text(title, y, 30, w=340, lines=4)]
        for part in parts(words if len(words) <= WORDS_MOST else words[:WORDS_MOST].rsplit(" ", 1)[0] + "…"):
            n = self.tall(part, 24, 330, 40)
            things.append(self.text(part, z + n / 2, 24, "soft", w=330, lines=40))
            z += n
        begin = z + 58
        for i, (label, do, *extra) in enumerate(does):
            things += self.pill(label, begin + i * 78, max(230, wide(label, 26) + 76), do, not i, **(extra[0] if extra else {}))
        return self.page(name, things, tall=begin + len(does) * 78 + 20 if does or begin > 430 else SIDE, **more)

    def facts(self, rows: Sequence[tuple[str, str]], begin: int) -> list[Thing]:
        return [thing for i, (label, value) in enumerate(rows) for thing in (
            self.text(label, begin + i * 76, 20, "soft", x=84, align="left"),
            self.text(value, begin + 26 + i * 76, 24, x=84, align="left", w=310, lines=1))]

    def tabs(self, rows: Sequence[tuple[str, str]], y: int, now: str, act: str, room: int = 340) -> list[Thing]:
        each = room // len(rows)
        begin, things = 233 - each * (len(rows) - 1) / 2, []
        for i, (value, words) in enumerate(rows):
            x, on = round(begin + i * each), value == now
            things += [self.box(x, y, each - 8, 52, "ink", do=f"{act}:{value}") if on else self.glass(x, y, each - 8, 52, do=f"{act}:{value}"),
                       self.text(words, y, 21, "on" if on else "ink", x=x)]
        return things

    def gauge(self, x: int, y: int, part: float, r: int = 46, thick: int = 7) -> list[Thing]:
        ring = {"type": "arc", "x": x, "y": round(y), "r": r, "thick": thick, "color": self.p["ink"]}
        return [{**ring, "opacity": 16}, {**ring, "round": True, "from": 0, "to": round(min(max(part, 0.02), 1) * 360)}]
