"""What Iris asks of the rest of ECH0: the same answer for a moment, and never one from before a change."""

import threading
import time

from backend.adapters.ech0 import Ech0, named
from ech0_plugin import errors


class Ctx:
    def __init__(self):
        self.asked, self.answer, self.wait = [], {"n": 1}, None
        self.log = self

    def info(self, message):
        self.asked.append(message)

    def listed(self, contract, version):
        return ["a"] if (contract, version) == ("nix.mcp", 2) else []

    def call(self, contract, version, operation, arguments, *, requester, timeout):
        self.asked.append((contract, version, operation, requester))
        answer = self.answer
        if self.wait and operation == "get":
            self.wait.wait(5)
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_a_contract_is_named_with_its_version():
    ech0 = Ech0(Ctx())
    assert named("nix.chat") == ("nix.chat", 1) and ech0.there("nix.mcp@2") and not ech0.there("nix.mcp")


def test_the_same_question_has_the_same_answer_for_a_moment():
    ctx = Ctx()
    ech0 = Ech0(ctx)
    assert ech0.read("nix.chat", "get") == ech0.read("nix.chat", "get") == {"n": 1} and len(ctx.asked) == 1
    ech0.read("nix.chat", "get", {"id": 1})
    ech0.read("nix.chat", "get", fresh=0)
    ech0.read("nix.chat", "get", requester={"who": "owner"})
    assert [who for *_, who in ctx.asked] == [{"who": "plugin"}] * 3 + [{"who": "owner"}]


def test_an_answer_from_before_a_change_is_not_kept_after_it():
    ctx = Ctx()
    ech0, ctx.wait, found = Ech0(ctx), threading.Event(), []
    slow = threading.Thread(target=lambda: found.append(ech0.read("nix.chat", "get")))
    slow.start()
    while not ctx.asked:
        time.sleep(0.01)
    ctx.answer = {"n": 2}
    ech0.write("nix.chat", "set")
    ctx.wait.set()
    slow.join(5)
    assert found == [{"n": 1}] and ech0.read("nix.chat", "get") == {"n": 2}


def test_one_that_does_not_answer_is_none_and_together_asks_nothing_of_nobody():
    ctx = Ctx()
    ctx.answer = errors.Failed("no")
    ech0 = Ech0(ctx)
    assert ech0.read("nix.chat", "get") is None and "Failed" in ctx.asked[-1] and ech0.together() == []
    assert ech0.together(("nix.a", "x"), ("nix.b", "y")) == [None, None]


def test_one_that_did_not_answer_is_asked_again_soon():
    ctx, ctx_answer = Ctx(), {"n": 3}
    ctx.answer = errors.Unavailable("starting")
    ech0 = Ech0(ctx)
    assert ech0.read("nix.marketplace", "get", fresh=600) is None and ech0.read("nix.marketplace", "get", fresh=600) is None
    assert len(ctx.asked) == 1, "not at once"
    ctx.answer = ctx_answer
    ech0.kept = {key: (at - 3, answer) for key, (at, answer) in ech0.kept.items()}
    assert ech0.read("nix.marketplace", "get", fresh=600) == {"n": 3}, "a part that was starting is not gone for ten minutes"
