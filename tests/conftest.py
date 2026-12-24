"""The plugin's own `backend`, and ECH0's runtime with its test kit (`sdk/python` of ECH0's repository): the one Python
already knows, else the repository this folder is in, else the one beside it (`../ech0`)."""

import importlib.util
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
RUNTIMES = [folder / place for folder in PLUGIN.parents for place in ("sdk/python", "ech0/sdk/python")]

if importlib.util.find_spec("ech0_plugin") is None:
    sys.path[:0] = [str(place) for place in RUNTIMES if (place / "ech0_plugin").is_dir()][:1]

from ech0_plugin.testing import no_desktop  # noqa: E402,F401 - after the path is set; nothing of a test shows on the screen
