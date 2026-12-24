"""What a view may hold, and what is said about the rest."""

import pytest
from backend.domain.cleaner import ALL_TEXT_MOST, words
from backend.domain.pieces import PIECES, PIECES_MOST
from backend.domain.view import clean, seal


def test_a_good_view_passes_as_it_is():
    given = {"pieces": [{"type": "ring", "value": 25.4, "tone": "live"}, {"type": "text", "text": 2, "size": "huge"},
                        {"type": "button", "text": {"es": "Uno más", "en": "One more"}, "do": "add", "strong": True},
                        {"type": "row", "text": "Pan", "note": "hoy", "do": "open:1"},
                        {"type": "input", "text": "Write", "ask": "What?", "do": "say"}], "refresh": 60}
    view, refresh, problems = clean(given, "es", title={"es": "Agua", "en": "Water"})
    assert problems == [] and refresh == 60
    assert view["title"] == "Agua" and [p["type"] for p in view["pieces"]] == ["ring", "text", "button", "row", "input"]
    assert view["pieces"][0]["value"] == 25 and view["pieces"][1]["text"] == "2" and view["pieces"][2]["text"] == "Uno más"
    assert clean(given, "en")[0]["pieces"][2]["text"] == "One more"


@pytest.mark.parametrize("answer", [None, [], "x", {}, {"pieces": "x"}])
def test_what_is_no_view_is_an_empty_one(answer):
    view, refresh, problems = clean(answer)
    assert view == {"pieces": []} and refresh is None and problems


@pytest.mark.parametrize(("piece", "said"), [
    ({"type": "video"}, "type"), ({"type": ["text"]}, "type"), ("text", "type"),
    ({"type": "button", "text": "x"}, "needs `do`"), ({"type": "ring", "value": "a"}, "number"), ({"type": "ring", "value": float("nan")}, "number"),
    ({"type": "text", "text": "x", "size": "giant"}, "size"), ({"type": "text", "text": "x", "color": "red"}, "color"),
    ({"type": "button", "text": "x", "do": "@settings"}, "Iris's own"), ({"type": "text", "text": "hello 🙂"}, "emoji"),
    ({"type": "row", "text": "x" * 61}, "cut"), ({"type": "button", "text": "x", "do": "a\nb"}, "short"),
])
def test_each_mistake_is_said_and_never_reaches_the_device(piece, said):
    view, _, problems = clean({"pieces": [piece]})
    assert any(said in p for p in problems)
    for made in view["pieces"]:
        assert set(made) <= PIECES[made["type"]][0] | {"type"} and len(made["text"]) <= 60 and "🙂" not in made["text"]
        assert not made.get("do", "").startswith("@")


def test_a_view_is_never_too_much_for_the_device():
    view, _, problems = clean({"pieces": [{"type": "text", "text": "á" * 5000}] * 50})
    assert len(view["pieces"]) <= PIECES_MOST and sum(len(p["text"]) for p in view["pieces"]) <= ALL_TEXT_MOST
    assert len(problems) >= 2
    assert len(clean({"pieces": [{"type": "ring", "value": 500}, {"type": "ring", "value": 1}]})[0]["pieces"]) == 1


def test_a_face_cannot_ask_to_be_called_all_the_time_and_iris_s_home_can():
    assert clean({"pieces": [], "refresh": 0.1})[1] == 5
    assert clean({"pieces": [], "refresh": 0.1}, own=True)[1] == 0.1
    assert clean({"pieces": [], "refresh": True})[1] is None
    for wild in (float("nan"), float("inf")):
        assert clean({"pieces": [], "refresh": wild}) == ({"pieces": []}, None, ["`refresh` is a number of seconds"])


def test_words_and_seal():
    assert words({"en": "x"}, "es") == "x" and words(None, "es") is None and words(True, "es") is None
    assert seal({"pieces": []}) == seal({"pieces": []}) != seal({"pieces": [1]}) and len(seal({})) == 16
