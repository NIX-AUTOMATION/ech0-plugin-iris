"""The other plugins' faces (`nix.faces@1`) and who asks, through ECH0's runtime (the ctx `setup` hands in)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..ports import FACES, PLUGIN, VERSION


class CtxFaces:
    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx
        self.me = ctx.name

    def listed(self) -> list[str]:
        return self._ctx.listed(FACES, VERSION)

    def providers(self) -> list[str]:
        return self._ctx.providers(FACES, VERSION)

    def describe_all(self, timeout: float) -> list[dict]:
        return self._ctx.call_all(FACES, VERSION, "describe", {}, timeout=timeout)

    def describe(self, face: str, timeout: float) -> Any:
        return self._ctx.call(FACES, VERSION, "describe", {}, plugin=face, timeout=timeout)

    def get(self, face: str, language: str, timeout: float) -> Any:
        return self._ctx.call(FACES, VERSION, "get", {"language": language}, plugin=face, timeout=timeout)

    def act(self, face: str, arguments: Mapping[str, Any], timeout: float) -> Any:
        return self._ctx.call(FACES, VERSION, "act", dict(arguments), plugin=face, requester=PLUGIN, timeout=timeout)


class CtxDoor:
    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx

    def caller(self) -> str | None:
        return self._ctx.caller()

    def requester(self) -> Any:
        return self._ctx.requester()
