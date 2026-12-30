"""1.9.1.9: a plain-text answer that was cut does not wait for its own model alone (the rule and why:
``hermes/tests/test_1_9_1_9_cut_answer_moves_on.py``; the core, ``others_go_on``, is the same file in both ports). Agent
Zero's own JSON replies were already written again by any model (``test_v1_9_1_5_walk_fan``)."""
from __future__ import annotations

import pytest

from test_v1_9_1_5_walk_fan import (  # noqa: F401  (fixtures, by name)
    HOME, NEXT, busy, clean, cut_once, free, plain_world, reply, rows_on, script, vt, warm, world)
import kame_decide as D
import kame_engine as K

SEEN = "The sky is blue because "
GO_ON = "go on, a user turn"


@pytest.fixture
def cut(world, monkeypatch):  # noqa: F811
    """The main writes ``SEEN`` and is cut; ``then`` is what it does when asked to go on. Returns what came out, how long
    after the cut another model was asked, and what each request was sent."""
    monkeypatch.setattr(K, "AIMessage", lambda content: ("ai", content))
    monkeypatch.setattr(K, "HumanMessage", lambda content: ("user", content))
    monkeypatch.setattr(K._KS, "CONTINUE_INSTRUCTION", GO_ON)

    def run(then, next_s=1.0, **extra):
        K.set_fallback_models(NEXT)
        free()
        cut_once(world, "home", SEEN, at=0.5, after=3.0)
        script(world, "home", rest=then)
        world.plan[NEXT] = lambda key, n: ("answer", next_s)
        sent, real = [], world.serve

        async def serve(name, key, ctx):
            sent.append((name, list(ctx.get("attempt_messages") or ctx["messages"])))
            return await real(name, key, ctx)
        world.serve = serve
        result, ctx, _ = reply(world, **extra)
        end = next(r for r in world.asked("home") if r["outcome"] == "cut by 503")["end"]
        other = [r["t"] - end for r in world.asked(NEXT)]
        return result, other, sent
    return run


@pytest.mark.parametrize("then", [("answer", 900.0), (busy, 0.3)], ids=["silent", "refusing"])
def test_another_model_goes_on_after_its_own_had_its_time(cut, then):
    result, other, sent = cut(then)
    assert result[0] == f"{SEEN}words of {NEXT}", "nothing repeated, nothing lost"
    assert other and D.CUT_OWN_S - 0.1 <= other[0] <= D.CUT_OWN_S + 1.0, other
    asked = next(messages for name, messages in sent if name == NEXT)
    assert asked[-2:] == [("ai", SEEN.rstrip()), ("user", GO_ON)], "a shape every provider takes"


def test_its_own_model_keeps_the_answer_when_it_goes_on(cut):
    result, other, sent = cut(("answer", 1.0))
    assert result[0] == f"{SEEN}words of home" and not other
    assert sent[-1][1][-1] == ("ai", SEEN.rstrip()), "asked as before"


@pytest.mark.parametrize("then, others", [(("answer", 900.0), 0), ((busy, 0.3), 1)], ids=["silent", "refusing"])
def test_one_request_at_a_time_stays_so(cut, monkeypatch, then, others):
    """"Save requests": nothing is asked beside a request that is open; another model goes on once its own refused."""
    monkeypatch.setattr(K, "_kame_legs_cap", lambda: 1)
    _result, other, _sent = cut(then, limit=30.0)
    assert len(other) == others


def test_never_switch_stays_on_its_model(cut, monkeypatch):
    monkeypatch.setattr(K, "_KAME_MODEL_SWITCH", "never")
    _result, other, _sent = cut((busy, 0.3), limit=30.0)
    assert not other


@pytest.mark.parametrize("learned, anyone", [(True, False), (False, True), (True, True), (False, False)])
def test_the_user_turn_is_added_once(world, monkeypatch, learned, anyone):  # noqa: F811
    """The provider is known to refuse a request ending in an answer half said, the next one of the list is asked, or both."""
    monkeypatch.setattr(K, "AIMessage", lambda content: ("ai", content))
    monkeypatch.setattr(K, "HumanMessage", lambda content: ("user", content))
    monkeypatch.setattr(K, "_KAME_NO_PREFILL", {HOME} if learned else set())
    monkeypatch.setattr(K, "_kame_can_continue", lambda owner, ctx: True)
    ctx = {"messages": ["hello"], "stitch_seen": SEEN, "anyone_goes_on": anyone, "kwargs": {}}
    K._kame_prepare_continuation(world.home, ctx, HOME)
    if anyone:
        K._kame_anyone_goes_on(ctx)
    turns = [role for role, _text in ctx["attempt_messages"][1:]]
    assert turns == (["ai", "user"] if learned or anyone else ["ai"])


def test_the_core_is_the_one_hermes_runs():
    assert D.CUT_OWN_S == D.RESERVE_S == 5.0
