"""1.9.0.7, MECHANISMS M4 (R6): a probe that lost the race is heard to its first working token, as 1.8.4.2 (S1e) to
1.9.0.6 did, so a busy model the user put first comes back once it serves again.

The owner's live A/B of 2026-12-04 (his keys, his list): after one 503 the main was asked beside every reply (a probe),
cut at the fallback's win before it could say a word, and never led again. The 1.9.0.7 walk closed every loser at the
win; the judge that heard the probe went with the old race paths (be233e7). Same defect for any model of the list: one
503 and it stayed out. A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import asyncio

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, clean, make_ctx  # noqa: F401
from test_v1_9_0_7_decide_wiring import (  # noqa: F401  (fixtures are used by name)
    HOME, NEXT, busy, reply, vt, world,
)
from test_v1_9_0_7_calls_every_leg import rows_on  # noqa: F401
import kame_decide as D
import kame_engine as K


def _busy_main_due(world):
    """The main said 503 on the reply before and its probe is due now (the A/B's round 7)."""
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)
    ledger = K._kame_ledger_get()
    assert ledger.model_state(HOME)["state"] == "busy"
    world.vt.advance(D.PROBE_S[0] + 1.0)
    world.log.clear()
    return ledger


def _new_rows(rows_on, before):
    return [r for r in rows_on()[before:] if r.get("record_type") != "close"]


def test_a_probe_that_lost_is_heard_and_its_model_leads_the_next_reply(world, rows_on):
    ledger = _busy_main_due(world)
    before = len(rows_on())
    world.plan["home"] = lambda key, n: ("answer", 3.0)        # the main's first word comes after the reply's own
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    t0 = world.vt.elapsed()
    result, _ctx, _ = reply(world, messages=("next question",))
    assert result[0] == f"answer from {NEXT}"
    assert world.vt.elapsed() - t0 < 2.0, "the reply is never held for the probe"
    assert sorted(r["who"] for r in world.asked()) == sorted([NEXT, "home"]), "the lead and the main's probe"
    assert ledger.model_state(HOME)["state"] == "busy", "its word has not come yet"
    world.vt.advance(5.0)
    assert ledger.model_state(HOME)["state"] == "ok", "the probe's first word, after the win, ends the busy state"
    probe = world.asked("home")
    assert len(probe) == 1 and probe[0]["outcome"] == "cut", probe
    assert probe[0]["cut"] - probe[0]["t"] == pytest.approx(3.0, abs=0.3), "heard to its first word, then closed"
    rows = _new_rows(rows_on, before)
    assert sorted((r["role"], r["outcome"]) for r in rows) == [("lead", "ok"), ("probe", "lost")], rows
    world.log.clear()
    world.plan["home"] = lambda key, n: ("answer", 0.5)
    world.plan[NEXT] = lambda key, n: ("answer", 0.5)
    result2, _c2, _ = reply(world, messages=("another question",))
    assert result2[0] == "answer from home"
    assert world.asked()[0]["who"] == "home", "the next reply starts on the main again"


def test_a_probe_heard_silent_is_busy_one_step_longer_and_closed(world, rows_on):
    ledger = _busy_main_due(world)
    before = len(rows_on())
    world.plan["home"] = lambda key, n: ("answer", 100.0)      # no word in its hearing time
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    result, _ctx, _ = reply(world, messages=("next question",))
    assert result[0] == f"answer from {NEXT}"
    world.vt.advance(D.PROBE_HEAR_S + 5.0)
    st = ledger.model_state(HOME)
    assert st["state"] == "busy" and st["n"] == 2, "silence past the hearing time is one more busy sign"
    probe = world.asked("home")
    assert len(probe) == 1 and probe[0]["outcome"] == "cut", probe
    assert probe[0]["cut"] - probe[0]["t"] == pytest.approx(D.PROBE_HEAR_S, abs=0.3), "closed at its hearing time"
    mine = [r for r in _new_rows(rows_on, before) if r["entry"] == HOME]
    assert [(r["role"], r["outcome"]) for r in mine] == [("probe", "lost")], "one row for its one request"


def test_a_probe_heard_failing_is_read_as_any_refusal(world, rows_on):
    ledger = _busy_main_due(world)
    before = len(rows_on())
    world.plan["home"] = lambda key, n: (busy, 3.0)            # its 503 comes after the reply's win
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    result, _ctx, _ = reply(world, messages=("next question",))
    assert result[0] == f"answer from {NEXT}"
    world.vt.advance(5.0)
    st = ledger.model_state(HOME)
    assert st["state"] == "busy" and st["n"] == 2, "its 503 after the win is one more busy sign"
    mine = [r for r in _new_rows(rows_on, before) if r["entry"] == HOME]
    assert len(mine) == 1, mine
    assert (mine[0]["role"], mine[0]["outcome"], mine[0]["kind"], mine[0]["status"]) == ("probe", "refused",
                                                                                         "server", 503), mine


def test_a_probe_kept_at_a_thinking_legs_claim_is_heard_too(world, rows_on):
    """L7's quiet guard: a leg that thinks first is the provisional winner and closes the silent ones. A probe is
    kept instead, and heard: its word after the reply's own still ends the busy state."""
    ledger = _busy_main_due(world)
    real = world.serve

    async def serve(who, key, ctx):
        if who == NEXT:
            rec = {"t": world.vt.elapsed(), "who": who, "key": key, "outcome": "open", "end": None, "cut": None}
            world.log.append(rec)
            await asyncio.sleep(0.5)
            if ctx.get("reasoning_callback") is not None:
                await ctx["reasoning_callback"]("thinking", "thinking")
            await asyncio.sleep(2.0)
            await ctx["response_callback"]("words", "words")
            rec.update(outcome="answered", end=world.vt.elapsed())
            return (f"answer from {who}", "")
        return await real(who, key, ctx)

    world.serve = serve
    world.plan["home"] = lambda key, n: ("answer", 4.0)        # silent at NEXT's first thought, speaks after its win
    ctx, lines = make_ctx(world.home)

    async def on_text(delta, full):
        lines.append(delta)

    async def on_think(delta, full):
        return None
    ctx["response_callback"], ctx["reasoning_callback"], ctx["tokens_callback"] = \
        K._kame_wrap_callbacks(ctx, on_text, on_think, None)
    ctx["identity"] = HOME
    ctx["messages"] = ["next question"]
    K._get_identity_state(HOME, KEYS)
    result = world.vt.run(K._kame_carousel(None, ctx), limit=3600.0)
    assert result[0] == f"answer from {NEXT}"
    assert ledger.model_state(HOME)["state"] == "busy"
    world.vt.advance(5.0)
    assert ledger.model_state(HOME)["state"] == "ok", "the kept probe spoke: its model serves again"
    probe = world.asked("home")
    assert len(probe) == 1 and probe[0]["cut"] - probe[0]["t"] == pytest.approx(4.0, abs=0.3), probe


@pytest.mark.parametrize("word_at,leads", [(3.0, True), (7.0, False)])
def test_a_good_model_heard_beside_the_reserve_leads_the_next_reply(world, rows_on, word_at, leads):
    """1.9.1.9: the main was silent a moment ago, so the reply starts on the Reserve at once with the main beside it. The
    main speaks after the win: inside RESERVE_S of when it left it leads the next reply, later it does not."""
    K.set_fallback_models(NEXT)
    K.set_reserve_models(NEXT)
    try:
        ledger = K._kame_ledger_get()
        ledger.slow(D.SILENT_MARK + HOME, NEXT, ledger.clock())
        before = len(rows_on())
        world.plan["home"] = lambda key, n: ("answer", word_at)
        world.plan[NEXT] = lambda key, n: ("answer", 1.0)
        t0 = world.vt.elapsed()
        result, _ctx, _ = reply(world)
        assert result[0] == f"answer from {NEXT}" and world.asked()[0]["who"] == NEXT
        assert world.vt.elapsed() - t0 < 1.5, "nothing is waited for the main"
        assert sorted(r["who"] for r in world.asked()) == sorted([NEXT, "home"]), "the Reserve, and the main beside it"
        world.vt.advance(8.0)
        assert [r["outcome"] for r in _new_rows(rows_on, before) if r["entry"] == HOME] == ["lost"], "heard: one row"
        world.log.clear()
        world.plan["home"] = world.plan[NEXT] = lambda key, n: ("answer", 0.5)
        reply(world, messages=("another question",))
        assert world.asked()[0]["who"] == ("home" if leads else NEXT), world.asked()
    finally:
        K.set_reserve_models("")
