"""What Iris's own screens ask of the rest of ECH0, by its contracts: a part that is not here, or does not answer, is
None and its screen says so.

Who asks: a look is this plugin's own (`{"who": "plugin"}`), and so is a touch that may have come from the AI's
`iris__control`. Only what the person's own finger touched (`view.sure`) carries the person on, with their click."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Mapping
from typing import Any

from ech0_plugin import errors

from ..ports import PLUGIN  # noqa: F401  (who asks: this plugin)
FRESH_S = 2.0
READ_S = 6.0
WRITE_S = 20.0
BASE = "ech0.base"


class Reach:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.log = ctx.log
        self.kept: dict[str, tuple[float, Any]] = {}

    def there(self, contract: str, version: int = 1) -> bool:
        """Some plugin here gives it, running or not."""
        return bool(self.ctx.listed(contract, version))

    def forget(self) -> None:
        self.kept = {}

    def _ask(self, contract: str, operation: str, arguments: Mapping[str, Any], requester: Any, timeout: float) -> Any:
        if contract == BASE:
            return self.ctx.base(operation, dict(arguments), timeout=timeout)
        name, _, version = contract.partition("@")
        return self.ctx.call(name, int(version or 1), operation, dict(arguments), requester=requester, timeout=timeout)

    def read(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, *, fresh: float = FRESH_S,
             requester: Any = None) -> Any:
        key = json.dumps([contract, operation, arguments, bool(requester)], sort_keys=True)
        found = self.kept.get(key)
        if found and time.monotonic() - found[0] < fresh:
            return found[1]
        try:
            answer = self._ask(contract, operation, arguments or {}, requester or PLUGIN, READ_S)
        except errors.CallError as err:
            if not isinstance(err, errors.Unavailable):
                self.log.info(f"{contract} {operation} did not answer Iris: {type(err).__name__}")
            answer = None
        if len(self.kept) > 200:
            self.forget()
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
