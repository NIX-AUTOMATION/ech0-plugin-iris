"""The person's AI (nix.chat@1): the same conversation as the panel's. What the person wrote, what it answered, what it is doing now,
and what it asks before it does something."""

from __future__ import annotations

from typing import Any

from ech0_plugin import errors

from ...domain.cleaner import drawable
from ...domain.glass import SIDE
from ...domain.kit import Thing
from ...domain.letters import bare, high, lines, parts, wide
from .scene import Quiet, Scene

SIZE, ROOM, MINE = 26, 336, 270
PAGE_HIGH = 3300   # of the 4000 points a view has
PAGE_LETTERS = 4800
PAGE_BUBBLES = 30  # two things each, of the 80 a canvas has; the rest is for what stays over them
ASK_MOST = 300     # the plugin agent cuts what it asks here, and does not say so
LINES_MOST = 40
WORKING_S, STILL_S = 1.2, 6.0
STEPS = {"run": ("Corriendo", "Running"), "edit": ("Editando", "Editing"), "write": ("Escribiendo", "Writing"),
         "delete": ("Borrando", "Deleting"), "read": ("Leyendo", "Reading"), "artifact": ("Creando", "Creating"),
         "show": ("Mostrando", "Showing"), "change": ("Cambiando", "Changing")}
QUIET_STEPS = {"search": ("Buscando en los archivos", "Searching the files"), "web": ("Buscando en la web", "Searching the web"),
               "plan": ("Planeando los pasos", "Planning the steps"), "memory": ("Buscando en tu memoria", "Searching your memory"),
               "remember": ("Guardando en tu memoria", "Saving to your memory"), "artifacts": ("Mirando tus artefactos", "Looking at your artifacts")}
ASKS = {"run": ("quiere usar la terminal", "wants to use the terminal"), "edit": ("quiere cambiar un archivo", "wants to change a file"),
        "write": ("quiere escribir un archivo", "wants to write a file"), "read": ("quiere leer un archivo", "wants to read a file"),
        "web": ("quiere entrar a la web", "wants to go on the web"), "delete": ("quiere borrar algo", "wants to delete something")}
MANNERS = {"balanced": ("Equilibrado", "Balanced", "te propone cosas", "answers and suggests"),
           "quiet": ("Silencioso", "Quiet", "lo hace y te dice una línea", "does it, says one line"),
           "conversational": ("Conversador", "Conversational", "explica y pregunta más", "explains and asks more"),
           "initiative": ("Con iniciativa", "Proactive", "se adelanta", "goes ahead")}


def doing(s: Scene, turn: dict[str, Any]) -> str:
    step = next(iter(reversed(turn.get("steps") or [])), None) or {}
    kind, detail = step.get("kind"), " ".join(str(step.get("detail") or "").split())
    if kind in QUIET_STEPS:
        return s.say(*QUIET_STEPS[kind])
    if kind == "note":
        return detail
    words = s.say(*STEPS[kind]) if kind in STEPS else s.say("Usando", "Using") if detail else s.say("Pensando", "Thinking")
    return f"{words} {detail.rsplit('/', 1)[-1] if kind != 'run' else detail}".strip()


def said(s: Scene, messages: list[dict[str, Any]], page: int) -> tuple[list[tuple[bool, str]], bool]:
    """The messages of a page, from the end back, as (it is the person's, words), and whether there are older ones."""
    pages: list[list[tuple[bool, str]]] = [[]]
    room, letters = PAGE_HIGH, PAGE_LETTERS
    for one in reversed(messages):
        mine = one.get("role") == "user"
        words = bare(str(one.get("text") or "")) or (s.say("[archivo]", "[file]") if one.get("files") else "")
        for part in reversed(parts(words)):
            h = lines(part, SIZE, MINE if mine else ROOM) * high(SIZE) + 48
            if pages[-1] and (h > room or len(part) > letters or len(pages[-1]) >= PAGE_BUBBLES):
                if len(pages) > page:
                    return pages[page][::-1], True
                pages.append([])
                room, letters = PAGE_HIGH, PAGE_LETTERS
            pages[-1].append((mine, part))
            room, letters = room - h, letters - len(part)
    return pages[min(page, len(pages) - 1)][::-1], False  # it may have got shorter meanwhile


def bubbles(s: Scene, shown: list[tuple[bool, str]], y: int) -> tuple[list[Thing], int]:
    things: list[Thing] = []
    for mine, words in shown:
        n = lines(words, SIZE, MINE if mine else ROOM)
        h = n * high(SIZE)
        if mine:
            real = MINE if n > 1 else wide(words, SIZE) + 4
            things += [s.glass(398 - real / 2 - 22, y + h / 2 + 12, real + 44, h + 24, radius=26),
                       s.text(words, y + h / 2 + 12, SIZE, x=376 - real, align="left", w=max(real, 10))]
            y += h + 48
        else:
            things.append(s.text(words, y + h / 2, SIZE, x=70, align="left", w=ROOM))
            y += h + 26
    return things, y


def running(s: Scene, settings: dict[str, Any]) -> dict[str, Any] | None:
    now = settings.get("running")
    if not isinstance(now, dict) or not now.get("id"):
        return None
    turn = s.read("nix.chat", "turn.get", {"id": now["id"]}, fresh=0.6)
    return turn if isinstance(turn, dict) and not turn.get("done") else None


def asking(s: Scene, turn: dict[str, Any], ask: dict[str, Any]) -> dict:
    """What it asks to be allowed. What is allowed is exactly what shows, to its end: when Iris cannot show it whole (a
    letter it does not draw, too many lines, or only its beginning came), it is answered on the computer."""
    detail, kind = str(ask.get("detail") or ask.get("tool") or ""), str(ask.get("kind") or "")
    size = 22 if len(detail) < 120 else 19
    whole = drawable(detail) and len(detail) < ASK_MOST and lines(detail, size, 300) <= LINES_MOST
    detail = detail if whole else detail[:200].rstrip() + "…"
    words = f"{s.agent} {s.say(*ASKS.get(kind, ('pide permiso', 'asks for permission')))}"
    h = min(lines(detail, size, 300), LINES_MOST) * high(size) + 28
    y = 176 + s.tall(words, 28, 370) / 2 + 26 + h / 2
    begin, which = y + h / 2 + 52, f"{turn['id']}:{ask['id']}"
    things = [s.mark("computer", 233, 116, 72), s.text(words, 184, 28, w=370, lines=2), s.glass(233, y, 340, h, radius=16),
              s.text(detail, y, size, w=300, lines=LINES_MOST)]
    if whole:
        things += [*s.pill("No", begin, 150, f"deny:{which}", x=143), *s.pill(s.say("Permitir", "Allow"), begin, 170, f"allow_once:{which}", True, x=311)]
        covers = ", ".join(map(str, ask.get("covers") or []))
        always = s.say("Permitir siempre", "Always allow") + (f": {covers}" if covers else "")
        if ask.get("always") and drawable(covers) and lines(always, 22, 330) <= 3:
            things.append(s.text(always, begin + 74, 22, "soft", w=330, lines=3, do=f"always:{which}"))
    else:
        things += [s.text(s.say("Iris no puede mostrarlo entero: contéstalo en la computadora.",
                                "Iris cannot show all of it: answer it on the computer."), begin - 6, 22, "warn", w=320),
                   *s.pill("No", begin + 78, 150, f"deny:{which}")]
    return s.page(s.agent, things, tall=begin + (190 if not whole else 130), awake=True, wake=True, sound="ding", refresh=WORKING_S)


def spoken(s: Scene, turn: dict[str, Any] | None) -> list[dict[str, Any]]:
    """What the conversation has, with what is being said now."""
    messages = list(s.need("nix.chat", "conversation.get", fresh=1.0).get("messages") or [])
    if not turn:
        return messages
    if not messages or messages[-1].get("role") != "user":
        messages.append({"role": "user", "text": turn.get("said") or ""})
    if turn.get("text"):
        messages.append({"role": "assistant", "text": turn["text"]})
    return messages


def welcome(s: Scene, settings: dict[str, Any]) -> list[Thing]:
    """A conversation that has nothing yet."""
    ready = (settings.get("provider") or {}).get("needs_key") is not True or any(one.get("ready") for one in settings.get("ways") or [])
    words = s.say("¿Qué hacemos?", "What shall we do?") if ready else s.say("Conecta tu IA en la computadora", "Connect your AI on the computer")
    return [s.mark("agent", 233, 178, 72), s.text(words, 262, 30, w=330)]


def buttons(s: Scene, settings: dict[str, Any], turn: dict[str, Any] | None) -> list[Thing]:
    """What stays over the conversation: the model, and what can be done now."""
    model = next((one.get("label") for one in settings.get("models") or [] if one.get("id") == settings.get("model")), None)
    top = s.text(model or settings.get("model") or "", 74, 19, do="go:models", opacity=75)
    if turn:
        return [top, s.box(233, 402, 84, 84, "ink", do=f"stop:{turn['id']}"), s.box(233, 402, 28, 28, "on", radius=7), s.spin()]
    faint = s.p["glass"] + 6
    found = [top, s.glass(143, 392, 62, 62, do="new", opacity=faint), s.mark("plus", 143, 392, 28),
             s.box(233, 402, 84, 84, "ink", do="say", ask=s.say(f"Escríbele a {s.agent}", f"Write to {s.agent}")), s.mark("edit", 233, 402, 36, "on")]
    if s.ech0.there("nix.memory"):
        found += [s.glass(323, 392, 62, 62, do="go:topics", opacity=faint), s.mark("chat", 323, 392, 28)]
    return found


def chat(s: Scene) -> dict:
    settings = s.need("nix.chat", "settings.get", fresh=1.0)
    turn, page = running(s, settings), s.sheet
    if turn and turn.get("asking"):
        return asking(s, turn, turn["asking"][0])
    shown, older = said(s, spoken(s, turn), page)
    things, y = [], 112
    if older:
        things += s.pill(s.say("Lo de antes", "Before this"), y + 26, 230, f"go:chat:{page + 1}")
        y += 84
    found, y = bubbles(s, shown, y)
    things += found
    if turn and not page and not turn.get("text"):
        things.append(s.text(doing(s, turn), y + 30, 24, "quiet", x=70, align="left", w=ROOM, lines=2))
        y += 74
    if not shown and not turn:
        things += welcome(s, settings)
    return s.page(s.agent, things, tall=max(SIDE + 1, y + 112), start="end", foot=True, top="deep", still=buttons(s, settings, turn),
                  refresh=WORKING_S if turn else STILL_S, awake=True if turn else None,
                  on={"left": "go:topics"} if s.ech0.there("nix.memory") else None)


def models(s: Scene) -> dict:
    settings = s.need("nix.chat", "settings.get")
    rows = [{"mark": "agent", "title": one.get("label") or one["id"], "note": s.words(one.get("note")), "do": f"model:{one['id']}",
             "end": "check" if one["id"] == settings.get("model") else ""} for one in settings.get("models") or [] if one.get("id")]
    return s.list(s.say("Modelo", "Model"), rows, turn="go:models:", at=s.sheet)


def topics(s: Scene) -> dict:
    """What the conversation is about, as the memory keeps it."""
    found = s.need("nix.memory", "subjects.list", {"limit": 60})
    rows = [{"mark": "chat", "title": one.get("title") or one.get("slug"), "note": s.ago(one.get("last_at")), "do": f"topic:{one['slug']}",
             "end": "live" if one.get("active") else "ink" if one.get("pinned") else ""} for one in found if one.get("slug")]
    return s.list(s.say("Temas", "Topics"), rows, turn="go:topics:", at=s.sheet, foot=[(s.say(f"Cómo es {s.agent}", f"How {s.agent} is"), "go:manner")])


def manner(s: Scene) -> dict:
    soul = s.need("nix.agent", "soul.get")
    now = (soul.get("values") or {}).get("profile")
    rows = [{"mark": "agent", "title": s.say(*MANNERS[one][:2]) if one in MANNERS else one, "note": s.say(*MANNERS[one][2:]) if one in MANNERS else "",
             "do": f"way:{one}", "end": "check" if one == now else ""} for one in soul.get("profiles") or MANNERS]
    return s.list(s.agent, rows)


def send(s: Scene, _which: str, value: str) -> None:
    if not value.strip():
        return
    if s.place.name != "chat":
        s.go("chat")
    s.place.arg = ""
    s.try_("nix.chat", "turn.send", {"text": value})


def answer(word: str) -> Any:
    def act(s: Scene, which: str, _value: str) -> None:
        turn, _, ask = which.partition(":")
        s.try_("nix.chat", "turn.answer", {"id": turn, "ask": ask, "answer": word})
    return act


def model(s: Scene, which: str, _value: str) -> None:
    if s.try_("nix.chat", "model.set", {"model": which}) is not None:
        s.back()


def topic(s: Scene, which: str, _value: str) -> None:
    if s.try_("nix.memory", "subjects.switch", {"slug": which}) is not None:
        s.go("chat", instead=True)


def way(s: Scene, which: str, _value: str) -> None:
    try:
        soul = s.need("nix.agent", "soul.get", fresh=0)
        s.do("nix.agent", "soul.save", {"values": {**soul["values"], "profile": which}})
    except (errors.CallError, Quiet, KeyError) as err:
        s.failed("soul.save", err)


SCREENS = {"chat": chat, "models": models, "topics": topics, "manner": manner}
ACTS = {"say": send, "stop": lambda s, which, _v: s.try_("nix.chat", "turn.stop", {"id": which}), "new": lambda s, _w, _v: s.try_("nix.chat", "conversation.new"),
        "deny": answer("deny"), "allow_once": answer("allow"), "always": answer("always"), "model": model, "topic": topic, "way": way}
SURE = frozenset(ACTS)
