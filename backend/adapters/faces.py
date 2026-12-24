"""The faces the other plugins give (`nix.faces@1`), asked in Iris's own name: a face never gets the person's click."""

from __future__ import annotations

from typing import Any

from ..domain.cleaner import words
from .ech0 import PLUGIN

CONTRACT, VERSION = "nix.faces", 1
DESCRIBE_S, GET_S, ACT_S = 3.0, 8.0, 20.0


class Faces:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    def listed(self) -> list[str]:
        """The plugins that give one, running or not."""
        return self.ctx.listed(CONTRACT, VERSION)

    def running(self) -> list[str]:
        return [name for name in self.ctx.providers(CONTRACT, VERSION) if name != self.ctx.name]

    def all(self, language: str) -> list[tuple[str, str, str]]:
        """Every face but Iris's own, by its title."""
        found = []
        for one in self.ctx.call_all(CONTRACT, VERSION, "describe", {}, timeout=DESCRIBE_S):
            if one["plugin"] == self.ctx.name:
                continue
            said = one["result"] if one["ok"] and isinstance(one["result"], dict) else {}
            found.append((one["plugin"], words(said.get("title"), language) or one["plugin"], words(said.get("note"), language) or ""))
        return sorted(found, key=lambda face: face[1].casefold())

    def _call(self, plugin: str, operation: str, arguments: dict[str, Any], timeout: float) -> Any:
        return self.ctx.call(CONTRACT, VERSION, operation, arguments, plugin=plugin, requester=PLUGIN, timeout=timeout)

    def title(self, plugin: str, language: str) -> str:
        """"" when it does not say it as it should."""
        said = self._call(plugin, "describe", {}, DESCRIBE_S)
        return (words(said.get("title"), language) if isinstance(said, dict) else None) or ""

    def get(self, plugin: str, language: str) -> Any:
        return self._call(plugin, "get", {"language": language}, GET_S)

    def act(self, plugin: str, do: str, value: str, language: str) -> None:
        self._call(plugin, "act", {"do": do, "value": value, "language": language}, ACT_S)
