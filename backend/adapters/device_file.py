"""What has to outlive a restart of the devices (their names and settings): one small file in the data folder,
`devices.json`, written whole. And the program a device may take, `backend/firmware.json`, shipped with the plugin."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware.json"


class DeviceFile:
    def __init__(self, folder: Path, firmware: Path = FIRMWARE) -> None:
        self.file = Path(folder) / "devices.json"
        self._firmware = firmware

    def read(self) -> dict[str, dict]:
        try:
            kept = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {k: v for k, v in kept.items() if isinstance(v, dict)} if isinstance(kept, dict) else {}

    def write(self, rows: Mapping[str, Mapping[str, Any]]) -> None:
        text = json.dumps(rows, ensure_ascii=False)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix(".new")
        new.write_text(text, encoding="utf-8")
        os.replace(new, self.file)

    def firmware(self) -> dict:
        try:
            return json.loads(self._firmware.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
