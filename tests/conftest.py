"""The plugin's own `backend`, and the runtime and its harness from the repository's sdk/python."""

import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
for folder in (Path(__file__).resolve().parents[5] / "sdk" / "python", PLUGIN):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from ech0_plugin.testing import no_desktop  # noqa: E402,F401
