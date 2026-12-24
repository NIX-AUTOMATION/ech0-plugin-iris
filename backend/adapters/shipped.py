"""The files that come with the plugin: which program of the device it names, and the guide to make a face.

The guide is a .txt because the Marketplace's archive leaves every .md file out."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ech0_plugin.platform.files import read_json

HERE = Path(__file__).resolve().parent


def firmware() -> dict[str, Any]:
    """{version, path, sha256, bytes} of the newest program."""
    found = read_json(HERE / "firmware.json", {})
    return found if isinstance(found, dict) else {}


def guide() -> str:
    return (HERE / "guide.txt").read_text(encoding="utf-8")
