"""Where Iris is in ECH0: only behind its row in Nodes. No row in Settings, no other door."""

import json
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
FICHA = json.loads((PLUGIN / "ech0.json").read_text(encoding="utf-8"))
SCREEN = (PLUGIN / "ui" / "screen.js").read_text(encoding="utf-8")


def test_it_has_no_row_in_settings_and_goes_back_to_nodes():
    assert "ui" not in FICHA and "placement" not in FICHA and FICHA["full_access"]["panel"] == "ui/screen.js"
    assert 'const NODES = "/v1/nodos";' in SCREEN and 'frame.back = NODES; frame.backLabel = say("Nodos", "Nodes");' in SCREEN
    assert "/v1/ajustes" not in SCREEN and "shell.nav(" not in SCREEN
    assert 'await ask("device.forget", { iris: d.iris }); go(NODES);' in SCREEN


def test_no_words_send_the_person_to_settings_for_it():
    for path in ("guide.json", "ech0.json", "ui/screen.js", "backend/guide.txt", "backend/features/making/handler.py"):
        text = (PLUGIN / path).read_text(encoding="utf-8")
        assert "Ajustes › Iris" not in text and "Settings › Iris" not in text, path
