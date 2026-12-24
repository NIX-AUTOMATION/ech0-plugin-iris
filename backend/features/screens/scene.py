"""One drawing, or one touch, of one device: what a screen needs in its hands. `State` is what outlives it: where the
person is and has been, and what each screen remembers of them (in memory: Iris starts at its home)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from ech0_plugin import errors

from ...domain.device import Device
from ...domain.kit import Kit
from ...domain.numbers import counted
from ...ports import Devices, Ech0, FaceRow, Log

TOLD_S = 3.0
BEEN_MOST = 20  # pages that back goes through
SOON_S = 1.2   # what ends within this shows its end at once, without a page that waits
LONG_S = 330.0  # the person may be asked on the computer meanwhile
MONTHS = {"es": ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"),
          "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")}


@dataclass
class Place:
    name: str
    arg: str = ""
    visit: int = 0


@dataclass
class State:
    been: list[Place] = field(default_factory=lambda: [Place("home")])
    visits: int = 0
    told: str = ""
    told_until: float = 0.0
    notes: dict[str, Any] = field(default_factory=dict)  # what a screen remembers: what was looked for, which page
    mine: dict[str, Any] = field(default_factory=dict)   # what only the person may read, read when they came in
    waits: dict[str, Any] | None = None                  # what is being done, or how it ended


class Quiet(Exception):
    """A part of ECH0 this screen is made of does not answer now."""


# Why a page cannot be drawn, or a touch did nothing: a part that is not there, or that answers another shape of thing.
UNREADABLE = (Quiet, errors.CallError, KeyError, IndexError, TypeError, ValueError, AttributeError, ArithmeticError)


def fields(answer: object) -> Mapping[str, Any]:
    """An answer's own fields; none when it is no object."""
    return answer if isinstance(answer, Mapping) else {}


def rows_in(answer: object, key: str) -> list[Mapping[str, Any]]:
    """The objects an answer has under `key`."""
    found = fields(answer).get(key)
    return [one for one in found if isinstance(one, Mapping)] if isinstance(found, list) else []


class Scene(Kit):
    def __init__(self, ech0: Ech0, devices: Devices, log: Log, device: Device, state: State, language: str, *, now: datetime,
                 requester: Any = None, sure: bool = False, faces: Callable[[], list[FaceRow]] = list) -> None:
        self.look = fields(ech0.read("nix.host", "look.get", fresh=5.0) if ech0.there("nix.host") else None)
        super().__init__(language, str(self.look.get("backdrop") or ""), self.look.get("theme") == "dia")
        self.ech0, self.devices, self.log, self.device, self.state, self.now, self.faces = ech0, devices, log, device, state, now, faces
        self.requester, self.sure = requester, sure
        self.told = state.told if state.told and time.monotonic() < state.told_until else ""

    # ---- where ---------------------------------------------------------------------------------------------------------

    @property
    def place(self) -> Place:
        return self.state.been[-1]

    @property
    def arg(self) -> str:
        return self.place.arg

    @property
    def sheet(self) -> int:
        """Which page of a long list."""
        return counted(self.arg)

    def go(self, name: str, arg: str = "", *, instead: bool = False) -> None:
        """To another page. `instead`: back does not come to this one."""
        self.state.visits += 1
        if name == "home":
            self.state.been = [Place("home")]
            return
        first, *others = self.state.been
        if instead:
            others = others[:-1]
        self.state.been = [first, *others[-BEEN_MOST:], Place(name, arg, self.state.visits)]

    def back(self) -> None:
        self.state.been = self.state.been[:-1] or self.state.been  # a new list: another question may be reading this one

    def note(self, key: str, usual: Any = None) -> Any:
        return self.state.notes.get(key, usual)

    def tell(self, words: str) -> None:
        self.state.told, self.state.told_until = words, time.monotonic() + TOLD_S
        self.told = words

    # ---- ECH0 ----------------------------------------------------------------------------------------------------------

    def read(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, **more: Any) -> Any:
        return self.ech0.read(contract, operation, arguments, **more)

    def need(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, **more: Any) -> Any:
        """The same, of what the page cannot be drawn without."""
        found = self.read(contract, operation, arguments, **more)
        if found is None:
            raise Quiet(f"{contract} {operation}")
        return found

    @property
    def here_too(self) -> bool:
        """ECH0's door counts this touch as one on the computer: from it, or in the person's own session through their tunnel."""
        return isinstance(self.requester, Mapping) and self.requester.get("off_computer") is False

    def mine(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None) -> Any:
        """What only the owner reads. A question that waits proves nobody, so it is read with the touch that comes here,
        and kept while the person stays."""
        key = f"{contract} {operation} {self.place.visit}"
        if key not in self.state.mine and self.here_too:
            self.state.mine = {key: self.read(contract, operation, arguments, fresh=0, requester=self.requester)}
        return self.state.mine.get(key)

    def do(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, **more: Any) -> Any:
        """Changes something. With the person's own click only when it was their finger."""
        return self.ech0.write(contract, operation, arguments, requester=self.requester if self.sure else None, **more)

    def do_here(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, **more: Any) -> Any:
        """What ECH0's door lets a page do only from this computer, or in the person's own session through their own
        tunnel: the same holds for Iris, which comes in by that door."""
        if not self.here_too:
            raise errors.Refused("only from this computer")
        return self.do(contract, operation, arguments, **more)

    def try_(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, told: str = "") -> Any:
        """`do`, and says so at the foot of the page: `told`, or that it was not possible. None: it was not."""
        try:
            found = self.do(contract, operation, arguments)
        except errors.CallError as err:
            self.failed(operation, err)
            return None
        if told:
            self.tell(told)
        return {} if found is None else found

    def failed(self, what: str, err: Exception) -> None:
        self.log.warning(f"{what} from Iris was not done: {type(err).__name__}")
        self.tell(self.say("No se pudo ahora", "It was not possible now"))

    def later(self, name: str, waiting: str, done: str, work: Callable[[Scene], Any]) -> None:
        """Something that may take a while, or that the person has to confirm on the computer: Iris waits with a page
        of its own and then says how it ended. `name` is the page's, `waiting` what there is to do meanwhile."""
        state, waits = self.state, {"name": name, "waiting": waiting, "ended": None, "well": True}
        ended = threading.Event()

        def run() -> None:
            try:
                said = work(self)
                waits["ended"] = said if isinstance(said, str) and said else done
            except Exception as err:  # noqa: BLE001 - this thread's last word: without it the page would wait for ever
                self.log.warning(f"{name} from Iris was not done: {type(err).__name__}")
                waits.update(ended=self.say("No se hizo", "It was not done"), well=False)
            finally:
                ended.set()
                self.ech0.forget()
                self.devices.tell()

        state.waits = waits
        threading.Thread(target=run, daemon=True, name="iris-later").start()
        ended.wait(SOON_S)
        self.go("waits", instead=self.place.name == "waits")

    # ---- words ---------------------------------------------------------------------------------------------------------

    @staticmethod
    def when(value: object) -> datetime | None:
        """A moment as ECH0's plugins write it, in this computer's time."""
        try:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return datetime.fromtimestamp(value / 1000 if value > 1e11 else value)
            found = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (ValueError, OverflowError, OSError):
            return None
        return (found if found.tzinfo else found.replace(tzinfo=UTC)).astimezone().replace(tzinfo=None)  # without one: UTC

    def ago(self, value: object) -> str:
        at = self.when(value)
        if at is None:
            return ""
        s = (self.now - at).total_seconds()
        if s < 60:
            return self.say("ahora", "now")
        if s < 3600:
            return self.say(f"hace {int(s // 60)} min", f"{int(s // 60)} min ago")
        days = (self.now.date() - at.date()).days
        if days <= 0:
            return self.say(f"hace {int(s // 3600)} h", f"{int(s // 3600)} h ago")
        if days == 1:
            return self.say("ayer", "yesterday")
        if days < 7:
            return self.say(f"hace {days} días", f"{days} days ago")
        month = MONTHS[self.language][at.month - 1]
        return f"{at.day} {month}" + (f" {at.year}" if at.year != self.now.year else "")

    @property
    def agent(self) -> str:
        """The name the person gave their AI."""
        soul = self.read("nix.agent", "soul.get", fresh=10.0) if self.ech0.there("nix.agent") else None
        return " ".join(str(fields(fields(soul).get("values")).get("name") or "").split())[:24] or self.say("Tu IA", "Your AI")

    @property
    def here(self) -> str:
        """The name of this computer, as Orbit has it or as it calls itself."""
        found = self.read("nix.orbit", "devices.list", fresh=20.0) if self.ech0.there("nix.orbit") else None
        for one in rows_in(found, "devices"):
            if one.get("self") and one.get("name"):
                return str(one["name"])
        host = self.read("nix.host", "host.get", fresh=20.0) if self.ech0.there("nix.host") else None
        return str(fields(host).get("name") or "ECH0")
