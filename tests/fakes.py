"""In-memory fakes of Iris's ports (backend/ports), held honest by tests/test_ports_contract.py."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from typing import Any

from ech0_plugin import errors

LOG = logging.getLogger("iris-test")


class FakeDeviceFile:
    def __init__(self, firmware: dict | None = None) -> None:
        self._raw: str | None = None
        self._firmware = firmware or {}

    def read(self) -> dict[str, dict]:
        kept = json.loads(self._raw) if self._raw else {}
        return {k: v for k, v in kept.items() if isinstance(v, dict)}

    def write(self, rows: Mapping[str, Mapping[str, Any]]) -> None:
        self._raw = json.dumps(rows, ensure_ascii=False)

    def firmware(self) -> dict:
        return dict(self._firmware)


class FakeFaces:
    """The other plugins' faces, by name: {"plugin": {"title": ..., "view": ...}}; `down` ones do not answer."""

    def __init__(self, faces: dict[str, dict] | None = None, me: str = "iris", down: set[str] | None = None) -> None:
        self.faces, self.me, self.down = faces or {}, me, down or set()
        self.acted: list[tuple[str, dict]] = []

    def listed(self) -> list[str]:
        return list(self.faces)

    def providers(self) -> list[str]:
        return [name for name in self.faces if name not in self.down]

    def describe_all(self, timeout: float) -> list[dict]:
        return [{"plugin": name, "ok": name not in self.down,
                 "result": {"title": face.get("title")} if name not in self.down else None}
                for name, face in self.faces.items()]

    def _up(self, face: str) -> dict:
        if face not in self.faces or face in self.down:
            raise errors.Unavailable(f"{face} does not answer")
        return self.faces[face]

    def describe(self, face: str, timeout: float) -> Any:
        return {"title": self._up(face).get("title")}

    def get(self, face: str, language: str, timeout: float) -> Any:
        return self._up(face).get("view") or {"pieces": [{"type": "text", "text": "hola"}]}

    def act(self, face: str, arguments: Mapping[str, Any], timeout: float) -> Any:
        self._up(face)
        self.acted.append((face, dict(arguments)))
        return None


class FakeDoor:
    def __init__(self, caller: str | None = None, requester: Any = None) -> None:
        self._caller, self._requester = caller, requester

    def caller(self) -> str | None:
        return self._caller

    def requester(self) -> Any:
        return self._requester


class FakeScreens:
    def __init__(self) -> None:
        self.homes: list[str] = []

    def home(self, device) -> None:
        self.homes.append(device.iris)
