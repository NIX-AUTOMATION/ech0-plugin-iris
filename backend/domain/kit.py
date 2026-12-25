"""What Iris's own screens are made of: the panel's rows, pills, marks and pages, on a round glass. Each function gives
the things of a canvas (canvas.py); `Kit.page` puts them on the panel's background, under the name of the page."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, TypedDict

from . import paint
from .cleaner import LANGUAGES, drawable, words
from .glass import SIDE
from .letters import high, lines, parts, wide

if TYPE_CHECKING:
    from typing import Unpack  # Python 3.11, and a plugin runs from 3.10 on

WORDS_MOST, HIGH_MOST = 2600, 3200  # of what a page says: it has 6000 letters and 4000 points in all
PART_LINES = 40  # of each text it is said in
ROWS_MOST, STORIES_MOST = 10, 9  # of one page of a list: a canvas has 80 things
MIDDLE = {1: 233, 2: 190, 3: 180}  # where a list this short begins, to be in the middle of the glass
DARK = {"ink": "#f4f3f1", "soft": "#c0beba", "quiet": "#a5a3a0", "live": "#86cfae", "warn": "#eeb28f", "bad": "#e48b78",
         "on": "#131312", "glass": 11, "edge": 22, "badge": "#10231a", "track": "#292829"}
LIGHT = {"ink": "#1a1a1a", "soft": "#4c4a47", "quiet": "#5a5854", "live": "#2f7d5a", "warn": "#b4501a", "bad": "#ad3e2d",
         "on": "#ffffff", "glass": 8, "edge": 22, "badge": "#ffffff", "track": "#c9c9c9"}
Thing = dict[str, Any]
Things = list[Thing]
Row = Mapping[str, Any]


class Faded(TypedDict, total=False):
    opacity: int


class Shape(Faded, total=False):
    """What a shape may say beside its place and its size."""

    radius: int
    line: str
    thick: int
    fixed: bool
    ask: str


class Touched(Shape, total=False):
    do: str


class Words(Faded, total=False):
    """What a text may say beside its words, its height and its size."""

    x: float
    w: float
    align: str
    lines: int
    space: int
    fixed: bool
    do: str


class Kit:
    def __init__(self, language: str = "es", backdrop: str = "arena", day: bool = False) -> None:
        self.language = language if language in LANGUAGES else "es"
        self.backdrop = backdrop if backdrop in paint.BACKDROPS else "arena"
        self.day = day
        self.p: dict[str, Any] = LIGHT if day else DARK
        self.told = ""  # a word at the foot, for a moment

    def say(self, es: str, en: str) -> str:
        return en if self.language == "en" else es

    def words(self, both: object, usual: str = "") -> str:
        """Text as ECH0's plugins give it: a string, or one per language."""
        return words(both, self.language) or usual

    # ---- pieces --------------------------------------------------------------------------------------------------------

    def text(self, words: object, y: float, size: int = 26, color: str = "ink", **more: Unpack[Words]) -> Thing:
        """`h` lines of it are what `lines` allows; its middle is `y`."""
        return {"type": "text", "text": str(words), "y": round(y), "size": size, "color": self.p.get(color, color),
                **({"weight": "light"} if size > 40 else {}), **more}

    def box(self, x: float, y: float, w: float, h: float, fill: str | None = None, **more: Unpack[Touched]) -> Thing:
        return {"type": "box", "x": round(x), "y": round(y), "w": round(w), "h": round(h), "radius": round(min(w, h)) // 2,
                **({"fill": self.p.get(fill, fill)} if fill else {}), **more}

    def glass(self, x: float, y: float, w: float, h: float, **more: Unpack[Touched]) -> Thing:
        more.setdefault("opacity", self.p["glass"])
        return self.box(x, y, w, h, "ink", **more)

    def mark(self, name: str, x: float, y: float, size: int | str = 28, color: str = "ink", **more: Unpack[Shape]) -> Thing:
        name = name if paint.drawn(name, size) else "plugin-maker"
        return {"type": "image", "png": paint.icon(name, size, self.p.get(color, color)), "x": round(x), "y": round(y), **more}

    def pill(self, words: str, y: float, w: float, do: str, strong: bool = False, x: float = 233, **more: Unpack[Shape]) -> list[Thing]:
        shape = self.box(x, y, w, 66, "ink", do=do, **more) if strong else self.glass(x, y, w, 66, do=do, **more)
        return [shape, self.text(words, y, 26, "on" if strong else "ink", x=x)]

    def toggle(self, x: float, y: float, on: bool) -> list[Thing]:
        return [self.box(x, y, 54, 30, "live") if on else self.box(x, y, 54, 30, "ink", opacity=22),
                self.box(x + (12 if on else -12), y, 22, 22, "#ffffff" if on else "ink")]

    def spin(self) -> Thing:
        return {"type": "arc", "r": 231, "thick": 5, "color": self.p["ink"], "round": True, "fixed": True, "move": [
            {"what": "from", "from": 0, "to": 360, "ms": 1300, "repeat": True},
            {"what": "to", "from": 70, "to": 430, "ms": 1300, "repeat": True}]}

    def caption(self, words: str, y: float) -> Thing:
        return self.text(words.upper(), y, 17, "soft", space=3)

    def tall(self, words: str, size: int, room: int, most: int = 99) -> int:
        """How high the words are when they break in `room`."""
        return min(lines(words, size, room), most) * high(size)

    # ---- a line of a list ----------------------------------------------------------------------------------------------

    def sign(self, y: float, row: Row) -> list[Thing]:
        """Its mark in its thin frame; the first letter of what has none that Iris can draw."""
        fade: Faded = {"opacity": 45} if row.get("dim") else {}
        if row.get("mark") and paint.drawn(row["mark"], "row"):
            return [self.mark(row["mark"], 96, y, "row", **fade)]
        letter = next((c for c in str(row.get("title") or "") if c.isalnum()), "·").upper()
        return [self.box(96, y, 52, 52, line=self.p["ink"], thick=1, opacity=self.p["edge"], radius=14),
                self.text(letter, y, 26, x=96, **fade)]

    def end(self, y: float, row: Row) -> list[Thing]:
        end = row.get("end")
        if row.get("on") is not None:
            return self.toggle(382, y, bool(row["on"]))
        if end in ("check", "plus"):
            return [self.mark(end, 382, y, 28)]
        return [self.box(384, y, 11, 11, end)] if end else []

    def touch(self, y: float, row: Row, h: float = 80) -> list[Thing]:
        """What makes the whole line answer to the finger."""
        return [self.box(233, y, 404, h, do=row["do"], **({"ask": row["ask"]} if row.get("ask") else {}))] if row.get("do") else []

    def beside(self, words: object, y: float, size: int, room: int, most: int, color: str = "ink", **more: Unpack[Faded]) -> Thing:
        """Words at the right of a line's mark, in at most `most` lines."""
        return self.text(words, y, size, color, x=136, align="left", w=room, lines=most, **more)

    def row(self, y: float, row: Row) -> list[Thing]:
        """{mark, title, note, do, end, on, dim, ask, lines}: as in the panel, its mark, its name, a note under it and what it
        has at its end (`on`: a switch; `end`: check, plus, or the colour of a dot)."""
        room = 214 if row.get("on") is not None else 232 if row.get("end") else 262
        fade: Faded = {"opacity": 45} if row.get("dim") else {}
        note, most = row.get("note"), row.get("lines", 1)
        return [*self.touch(y, row), *self.sign(y, row),
                self.beside(row["title"], y - 14 if note else y, 24 if most > 1 else 26, room, most, **fade),
                *([self.beside(note, y + 17, 20, room, 1, "soft")] if note else []), *self.end(y, row)]

    def rows(self, rows: Sequence[Row], begin: int = 128, step: int = 86) -> list[Thing]:
        return [thing for i, row in enumerate(rows) for thing in self.row(begin + i * step, row)]

    def story(self, y: float, row: Row) -> list[Thing]:
        """The same with a line over it: who and when, then what in two lines."""
        return [*self.touch(y, row, 100), *self.sign(y, row), self.beside(row["over"], y - 32, 19, 232, 1, "soft"),
                self.beside(row["title"], y + 12, 24, 232, 2), *self.end(y, row)]

    # ---- pages ---------------------------------------------------------------------------------------------------------

    def page(self, name: str, things: Sequence[Thing], *, tall: float = SIDE, foot: bool = False, top: str = "top",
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
        most = most or (STORIES_MOST if story else ROWS_MOST)
        pages = max((len(rows) + most - 1) // most, 1)
        at = min(max(at, 0), pages - 1) if turn else 0
        shown, step = rows[at * most:(at + 1) * most], 112 if story else 86
        begin = begin or (138 if story else 128 if pages > 1 or foot else MIDDLE.get(len(shown), 128))
        things = [*head, *(t for i, row in enumerate(shown) for t in (self.story if story else self.row)(begin + i * step, row))]
        y = begin + len(shown) * step + (6 if story else 0)
        pills = [*(self._turns(at, pages, turn) if turn else []), *foot]
        for i, (label, do) in enumerate(pills):
            things += self.pill(label, y + i * 78, max(200, wide(label, 26) + 70), do)
        end = y + len(pills) * 78
        return self.page(name, things, tall=end + (30 if pills else 52) if end > 420 else SIDE, **more)

    def _turns(self, at: int, pages: int, turn: str) -> Sequence[tuple[str, str]]:
        """The ways from page `at` of a list to the ones beside it."""
        ways = ((at - 1, self.say("Los anteriores", "The ones before")), (at + 1, self.say("Más", "More")))
        return [(label, f"{turn}{page}") for page, label in ways if 0 <= page < pages]

    def fits(self, words: str) -> bool:
        """`plain` shows them to their last letter."""
        return (drawable(words) and len(words) <= WORDS_MOST and self.tall(words, 24, 330, 10_000) <= HIGH_MOST
                and all(lines(part, 24, 330) <= PART_LINES for part in parts(words)))

    def plain(self, name: str, sign: str, title: str, words: str = "", does: Sequence[tuple[Any, ...]] = (), **more: Any) -> dict[str, Any]:
        """A page that says one thing: its mark, its name, its words and what can be done, (words, do[, more])."""
        t = self.tall(title, 30, 340, 4)
        y = 176 + t / 2
        z = y + t / 2 + 12
        things = [self.mark(sign, 233, 122, 72), self.text(title, y, 30, w=340, lines=4)]
        for part in parts(words if len(words) <= WORDS_MOST else words[:WORDS_MOST].rsplit(" ", 1)[0] + "…"):
            n = self.tall(part, 24, 330, PART_LINES)
            things.append(self.text(part, z + n / 2, 24, "soft", w=330, lines=PART_LINES))
            z += n
        begin = z + 58
        for i, (label, do, *extra) in enumerate(does):
            things += self.pill(label, begin + i * 78, max(230, wide(label, 26) + 76), do, not i, **(extra[0] if extra else {}))
        return self.page(name, things, tall=begin + len(does) * 78 + 20 if does or begin > 430 else SIDE, **more)

    def facts(self, rows: Sequence[tuple[str, str]], begin: float) -> Things:
        return [thing for i, (label, value) in enumerate(rows) for thing in (
            self.text(label, begin + i * 76, 20, "soft", x=84, align="left"),
            self.text(value, begin + 26 + i * 76, 24, x=84, align="left", w=310, lines=1))]

    def tabs(self, rows: Sequence[tuple[str, str]], y: float, now: str, act: str, room: int = 340) -> Things:
        each = room // len(rows)
        begin, things = 233 - each * (len(rows) - 1) / 2, []
        for i, (value, label) in enumerate(rows):
            x, on = round(begin + i * each), value == now
            things += [self.box(x, y, each - 8, 52, "ink", do=f"{act}:{value}") if on else self.glass(x, y, each - 8, 52, do=f"{act}:{value}"),
                       self.text(label, y, 21, "on" if on else "ink", x=x)]
        return things

    def gauge(self, x: float, y: float, part: float, r: int = 46, thick: int = 7) -> Things:
        ring = {"type": "arc", "x": x, "y": round(y), "r": r, "thick": thick, "color": self.p["ink"]}
        return [{**ring, "opacity": 16}, {**ring, "round": True, "from": 0, "to": round(min(max(part, 0.02), 1) * 360)}]
