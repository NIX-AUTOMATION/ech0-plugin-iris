"""What Iris's own pages ask of the rest of ECH0, by its contracts: a part that is not here, or does not answer, is None
and its page says so.

Who asks: a look is this plugin's own (`{"who": "plugin"}`), and so is a touch that may have come from the AI's
`iris__control`. Only what the person's own finger touched (`view.sure`) carries the person on, with their click."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Mapping
from typing import Any

from ech0_plugin import errors

PLUGIN = {"who": "plugin"}
FRESH_S = 2.0
READ_S = 6.0
WRITE_S = 20.0
KEPT_MOST = 200
BASE = "ech0.base"


def named(contract: str) -> tuple[str, int]:
    """`nix.mcp@2`; the first version needs no number."""
    name, _, version = contract.partition("@")
    return name, int(version or 1)


class Ech0:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.lock = threading.Lock()
        self.kept: dict[str, tuple[float, Any]] = {}
        self.age = 0  # goes up when what is kept becomes old: an answer asked for before is not kept after

    def there(self, contract: str) -> bool:
        """Some plugin here gives it, running or not."""
        return bool(self.ctx.listed(*named(contract)))

    def forget(self) -> None:
        with self.lock:
            self.kept, self.age = {}, self.age + 1

    def _ask(self, contract: str, operation: str, arguments: Mapping[str, Any], requester: Any, timeout: float) -> Any:
        if contract == BASE:
            return self.ctx.base(operation, dict(arguments), timeout=timeout)
        return self.ctx.call(*named(contract), operation, dict(arguments), requester=requester, timeout=timeout)

    def read(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, *, fresh: float = FRESH_S,
             requester: Any = None) -> Any:
        """None: it did not answer. The same question within `fresh` seconds has the same answer; one that had none is asked
        again soon."""
        key = json.dumps([contract, operation, arguments, bool(requester)], sort_keys=True)
        with self.lock:
            found, age = self.kept.get(key), self.age
        if found and time.monotonic() - found[0] < (min(fresh, FRESH_S) if found[1] is None else fresh):
            return found[1]
        try:
            answer = self._ask(contract, operation, arguments or {}, requester or PLUGIN, READ_S)
        except errors.CallError as err:
            if not isinstance(err, errors.Unavailable):
                self.ctx.log.info(f"{contract} {operation} did not answer Iris: {type(err).__name__}")
            answer = None
        with self.lock:
            if age == self.age:
                if len(self.kept) >= KEPT_MOST:
                    self.kept = {}
                self.kept[key] = (time.monotonic(), answer)
        return answer

    def together(self, *asked: tuple[Any, ...]) -> list[Any]:
        """Several reads at once: (contract, operation[, arguments])."""
        found: list[Any] = [None] * len(asked)

        def one(i: int) -> None:
            found[i] = self.read(*asked[i])

        threads = [threading.Thread(target=one, args=(i,), daemon=True) for i in range(1, len(asked))]
        for thread in threads:
            thread.start()
        if asked:
            one(0)
        for thread in threads:
            thread.join(READ_S + 1)
        return found

    def write(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, *, requester: Any = None,
              timeout: float = WRITE_S) -> Any:
        """Raises errors.CallError with why not."""
        try:
            return self._ask(contract, operation, arguments or {}, requester or PLUGIN, timeout)
        finally:
            self.forget()
