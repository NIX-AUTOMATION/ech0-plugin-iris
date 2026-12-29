"""What Iris's features need from outside, as interfaces. The adapters (backend/adapters) implement them; `setup` builds
them and hands them in; tests/test_ports_contract.py holds the in-memory fakes (tests/fakes.py) to the real adapters.

- Faces: the other plugins' faces (`nix.faces@1`), through ECH0.
- Door: who asks this plugin now (the caller, and the requester the door vouched for).
- Reach: the rest of ECH0 by its contracts, for Iris's own screens (adapters/reach.py).
- DeviceFile: what outlives a restart of the devices (<data>/devices.json) and the program a device may take.
- Devices: every Iris that came in, what it is asked to do and its glass (adapters/devices.py): the link to the device.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Protocol

FACES, VERSION = "nix.faces", 1
# Who asks when Iris itself looks or touches: this plugin, never the person (only `view.sure` carries the person on).
PLUGIN = {"who": "plugin"}


class Faces(Protocol):
    me: str

    def listed(self) -> list[str]:
        """The plugins that give a face, running or not."""

    def providers(self) -> list[str]:
        """The plugins that give a face and run now."""

    def describe_all(self, timeout: float) -> list[dict]:
        """Every face's `describe`: [{"plugin", "ok", "result"}]."""

    def describe(self, face: str, timeout: float) -> Any: ...

    def get(self, face: str, language: str, timeout: float) -> Any: ...

    def act(self, face: str, arguments: Mapping[str, Any], timeout: float) -> Any:
        """Asked as this plugin (PLUGIN). Raises the runtime's CallError."""


class Door(Protocol):
    def caller(self) -> str | None: ...

    def requester(self) -> Any: ...


class Reach(Protocol):
    log: Any

    def there(self, contract: str, version: int = 1) -> bool: ...
    def forget(self) -> None: ...
    def read(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, *, fresh: float = ...,
             requester: Any = None) -> Any: ...
    def together(self, *asked: tuple[Any, ...]) -> list[Any]: ...
    def write(self, contract: str, operation: str, arguments: Mapping[str, Any] | None = None, *, requester: Any = None,
              timeout: float = ...) -> Any: ...


class DeviceFile(Protocol):
    def read(self) -> dict[str, dict]:
        """What was kept of each device by its name; {} when nothing (or nothing readable) was."""

    def write(self, rows: Mapping[str, Mapping[str, Any]]) -> None:
        """Keep them whole. Raises OSError when it cannot."""

    def firmware(self) -> dict:
        """The program a device may take ({"version", "path", "sha256", "bytes"}), or {}."""


class Device(Protocol):
    """One Iris (adapters/devices.py Device): its name, settings, what it said, where it is and what it shows."""

    iris: str
    name: str
    settings: dict
    said: dict
    face: str
    language: str
    shown: Any
    touched: Any
    glass: bytes | None
    glass_turn: int
    state: Any

    @property
    def new(self) -> bool: ...
    @property
    def whole(self) -> bool: ...
    @property
    def here(self) -> bool: ...


class Devices(Protocol):
    """Every Iris that came in (adapters/devices.py Devices)."""

    all: Any
    changed: Any
    pictures: Any

    def of(self, iris: str) -> Device: ...
    def find(self, iris: str = "") -> Device | None: ...
    def tell(self) -> None: ...
    def order(self, device: Device, does: str, **with_: Any) -> None: ...
    def set(self, device: Device, given: Mapping[str, Any]) -> None: ...
    def keep(self) -> None: ...
    def look(self, device: Device) -> None: ...
    def update(self, device: Device) -> bool: ...
    def newer(self, device: Device) -> str: ...
    def watch(self, device: Device) -> None: ...
    def show(self, device: Device, view: dict, seconds: float) -> None: ...
    def told(self) -> None: ...
    def keep_picture(self, name: str, data: bytes) -> None: ...
    def wait_for(self, until: Callable[[], Any], seconds: float) -> Any: ...
