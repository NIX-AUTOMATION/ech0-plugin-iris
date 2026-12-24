"""The devices that came in: the file that outlives a restart, many at once, and what is let go."""

import json
import threading
import time

import pytest
from backend.adapters.devices import DEVICES_MOST, Devices

SAID = {"version": "0.5.0", "battery": 80, "wifi": -50}


class Log:
    def __init__(self):
        self.said = []

    def warning(self, message):
        self.said.append(message)


@pytest.fixture
def devices(tmp_path):
    made = Devices(tmp_path / "devices.json", {"version": "0.6.0", "path": "/iris/iris-0.6.0.bin", "sha256": "a" * 64}, Log(), lambda: None)
    yield made
    made.stop()


def again(devices):
    return Devices(devices.file, {}, Log(), lambda: None)


@pytest.mark.parametrize("kept", [
    "", "{", "[1]", "null", '{"a": 5}',
    '{"a": {"at": "yesterday", "said": 7, "settings": [], "name": 3}}', '{"a": {"at": NaN, "said": {"version": []}}}',
    '{"a": {"at": 1e300, "settings": {"light": NaN, "home": 5}}}',
])
def test_a_file_that_is_broken_never_keeps_the_plugin_from_starting(tmp_path, kept):
    file = tmp_path / "devices.json"
    file.write_text(kept, encoding="utf-8")
    devices = Devices(file, {}, Log(), lambda: None)
    one = devices.of("a")
    assert one.settings["light"] == 80 and one.said == {} and 0 <= one.at < 1e10


def test_what_a_device_was_outlives_a_restart(devices):
    one = devices.of("a")
    devices.heard(one, {**SAID, "secret": "x", "network": "n" * 65})
    devices.rename(one, "  La  cocina ")
    devices.set(one, {"light": 20})
    kept = again(devices).find("a")
    assert kept.name == "La cocina" and kept.settings["light"] == 20 and kept.said == SAID and kept.at > 1e9
    assert [file.name for file in devices.file.parent.iterdir()] == ["devices.json"]


def test_many_at_once_leave_a_whole_file(devices):
    def change(i):
        for n in range(12):
            one = devices.of(f"d{i}")
            devices.heard(one, {**SAID, "battery": n})
            devices.set(one, {"volume": n})
            devices.everyone()

    threads = [threading.Thread(target=change, args=(i,)) for i in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert devices.log.said == []
    kept = json.loads(devices.file.read_text(encoding="utf-8"))
    assert {iris: one["settings"]["volume"] for iris, one in kept.items()} == {f"d{i}": 11 for i in range(6)}


def test_a_stranger_does_not_push_out_the_one_with_a_name(devices):
    devices.rename(devices.of("mine"), "Cocina")
    for i in range(DEVICES_MOST * 2):
        devices.of(f"other-{i}")
    assert len(devices.everyone()) == DEVICES_MOST and devices.find("mine").name == "Cocina"


def test_one_that_is_forgotten_leaves_nothing_waiting(devices):
    one = devices.of("a")
    devices.answered(one, devices.asks(one))
    clock = devices.leaving["a"]
    devices.forget(one)
    clock.join(2)
    assert devices.leaving == {} and not clock.is_alive() and devices.everyone() == []
    devices.answered(one, devices.asks(one))
    assert devices.leaving == {}, "its last question, answered later, starts nothing"


def test_an_update_that_did_not_work_is_not_waited_for_for_ever(devices, monkeypatch):
    one = devices.of("a")
    devices.heard(one, SAID)
    assert devices.update(one) and devices.updating(one)
    now = time.monotonic()
    monkeypatch.setattr("backend.adapters.devices.time.monotonic", lambda: now + 601)
    told = []
    devices.told = lambda: told.append(1)
    assert not devices.updating(one)
    devices.heard(one, SAID)
    assert one.updating == 0 and told, "the page hears of it"


def test_a_version_with_strange_letters_is_an_old_one(devices):
    one = devices.of("a")
    devices.heard(one, {"version": "0.²"})
    assert devices.newer(one) == "0.6.0" and not one.whole


def test_two_of_the_same_touch_at_once_count_once(devices):
    one, first = devices.of("a"), []
    threads = [threading.Thread(target=lambda: first.append(devices.first_time(one, "t1"))) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(first) == [False] * 7 + [True] and devices.first_time(one, "") and devices.first_time(one, "")


def test_a_view_of_the_ai_goes_when_its_time_ends(devices):
    one = devices.of("a")
    devices.show(one, {"pieces": []}, 0.05)
    assert devices.showing(one)[0] == {"pieces": []}
    time.sleep(0.06)
    assert devices.showing(one) is None and one.shown is None and devices.touched(one, "x", "") is False
