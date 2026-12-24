"""How the words of an answer break on the glass, and what numbers from outside may be."""

import pytest
from backend.domain.letters import bare, high, lines, parts, wide
from backend.domain.numbers import bounded, counted


def test_words_break_where_the_device_breaks_them():
    assert lines("Hello", 26, 300) == 1 and lines("Hello\nAna", 26, 300) == 2 and lines("word " * 20, 26, 300) > 3
    assert lines("a" * 100, 26, 300) == -(-wide("a" * 100, 26) // 300), "one long word is cut where the line ends"
    assert wide("", 26) == 0 and high(26) == 31


def test_a_long_answer_is_cut_where_a_sentence_ends_and_loses_nothing():
    text = "A short one. " * 100
    cut = parts(text)
    assert all(len(one) <= 560 for one in cut) and all(one.endswith(".") for one in cut)
    assert " ".join(cut) == text.strip() and parts("") == [] and parts("x" * 1200) == ["x" * 280] * 3 + ["x" * 360]


def test_the_signs_of_markdown_are_not_read_out():
    assert bare("## Today\n- **One**\n- [two](https://example.com)\n\n| a | b |\n|---|---|\n| 1 | 2 |\n```py\nx\n```") == "Today\n• One\n• two\n\na · b\n1 · 2\nx"


@pytest.mark.parametrize(("text", "number"), [("12", 12), ("", 0), ("²", 0), ("-1", 0), ("1e9", 0), ("٣", 0), ("9" * 400, 0)])
def test_a_number_of_a_touch_is_only_plain_digits(text, number):
    assert counted(text) == number


def test_a_number_stays_inside_its_bounds():
    assert [bounded(value, 0, 10, 5) for value in (-1, 3, 99, "x", None, True, float("nan"))] == [0, 3, 10, 5, 5, 5, 5]
