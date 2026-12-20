"""1.9.1.5 in Agent Zero: an answer has won when it ENDS, not when it begins (the owner's step of 2026-12-20 14:24: 860 s).

Of the answers that began in his Agent Zero 11% broke: most with a 503 within 2 s of their first word, the rest silent until
the 45 s cut. The first word had closed every other request, so each break started the wait again from zero, and an answer
that came meanwhile was thrown away. Now the other requests stay open while an answer of Agent Zero's own is written: one
that speaks waits for its turn and takes the screen when the first breaks or goes silent. A virtual clock, no network.
"""
from __future__ import annotations

import asyncio

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixtures are used by name)
from test_v1_9_0_7_decide_wiring import NEXT, NEXT_ID, THIRD, THIRD_ID, busy
from test_v1_9_1_5_walk_fan import (  # noqa: F401
    JSON, KEYS, LATE, events, free, plain_world, reply, rows_on, script, timetable, vt, world,
)
import kame_decide as D
import kame_engine as K

WHOLE = JSON + ' air scatters blue light"]}'


def begins(world, who, at, then, after=0.4, shown=JSON, which=(1,), whole=WHOLE):
    """The requests ``which`` of ``who`` show ``shown`` at ``at`` s; ``after`` s later they ``breaks`` (a 503) or ``goes on``
    to its end. ``freezes``: never another word."""
    real, n = world.serve, {"n": 0}

    async def serve(name, key, ctx):
        if name != who:
            return await real(name, key, ctx)
        n["n"] += 1
        if n["n"] not in which:
            return await real(name, key, ctx)
        rec = {"t": world.vt.elapsed(), "who": name, "key": key, "outcome": "open", "end": None, "cut": None}
        world.log.append(rec)
        try:
            await asyncio.sleep(at)
            await ctx["response_callback"](shown, shown)
            await asyncio.sleep(3600.0 if then == "freezes" else after)
            if then == "goes on":
                await ctx["response_callback"](whole[len(shown):], whole)
        except asyncio.CancelledError:
            rec.update(outcome="cut", cut=world.vt.elapsed(), end=world.vt.elapsed())
            raise
        if then == "breaks":
            rec.update(outcome="broke", end=world.vt.elapsed())
            raise busy()
        rec.update(outcome="answered", end=world.vt.elapsed())
        return (whole, "")
    world.serve = serve


@pytest.fixture
def two(world, monkeypatch):
    """The reply's request and one to the next model leave together, on free keys; nothing else is sent by the race."""
    monkeypatch.setattr(D, "_race_leg", timetable((), (0.0,)))
    K.set_fallback_models(NEXT)
    free()
    world.plan["home"] = lambda key, n: LATE
    return world


def took(world, **kw):
    t0 = world.vt.elapsed()
    result, ctx, _ = reply(world, **kw)
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    return result[0], world.vt.elapsed() - t0, ctx


def test_one_that_breaks_after_its_first_word_does_not_start_the_wait_again(two):
    begins(two, "home", 1.0, "breaks")
    two.plan[NEXT] = lambda key, n: ("answer", 5.0)
    screen = []
    said, s, _ = took(two, screen=screen)
    assert said == f"answer from {NEXT}" and len(two.asked(NEXT)) == 1, "the request already out, not a new one"
    assert s == pytest.approx(5.0, abs=0.3), "5 s from the start of the reply, not from the break"
    assert screen == [JSON, f"words of {NEXT}"], "the new answer alone takes the screen"


def test_one_that_goes_silent_gives_way_to_the_next_to_speak(two, rows_on):
    """14:24: 3.6-flash began at +52 s and froze; 3.5-flash spoke at +65 s and its answer was thrown away."""
    begins(two, "home", 1.0, "freezes")
    two.plan[NEXT] = lambda key, n: ("answer", 6.0)
    screen = []
    said, s, _ = took(two, screen=screen)
    assert said == f"answer from {NEXT}" and s == pytest.approx(6.0, abs=0.3)
    assert screen == [JSON, f"words of {NEXT}"]
    assert [r["outcome"] for r in two.asked("home")][:1] == ["cut"], "closed when the reply had its answer"
    won = [r for r in rows_on() if r["outcome"] == "ok"]
    assert len(won) == 1 and won[0]["entry"] == NEXT_ID and won[0]["ms_to_first_text"] == pytest.approx(6000, abs=300)


def test_one_that_speaks_meanwhile_waits_for_its_turn(two):
    begins(two, "home", 1.0, "freezes")
    two.plan[NEXT] = lambda key, n: ("answer", 1.5)
    said, s, _ = took(two)
    assert said == f"answer from {NEXT}"
    assert s == pytest.approx(1.0 + K._KAME_GIVE_WAY_S, abs=0.3), "a short silence is enough with an answer waiting"


def test_an_answer_that_goes_on_is_the_reply_though_another_spoke(two):
    begins(two, "home", 1.0, "goes on", after=1.5)
    two.plan[NEXT] = lambda key, n: ("answer", 1.2)
    screen = []
    said, s, _ = took(two, screen=screen)
    assert said == WHOLE and s == pytest.approx(2.5, abs=0.3) and screen == [JSON, WHOLE]
    two.vt.advance(1.0)
    assert [r["outcome"] for r in two.asked(NEXT)] == ["cut"]


def test_the_longer_it_has_written_the_longer_its_pause_may_be(two):
    """A long answer that stops for 3 s is not thrown away for one that has only begun."""
    real = two.serve

    async def serve(name, key, ctx):
        if name != "home":
            return await real(name, key, ctx)
        rec = {"t": two.vt.elapsed(), "who": name, "key": key, "outcome": "open", "end": None, "cut": None}
        two.log.append(rec)
        text = JSON
        for wait, words in ((1.0, ""), *[(1.0, " and so on")] * 10, (3.0, '"]}')):
            await asyncio.sleep(wait)
            text += words
            await ctx["response_callback"](words or text, text)
        rec.update(outcome="answered", end=two.vt.elapsed())
        return (text, "")
    two.serve = serve
    two.plan[NEXT] = lambda key, n: ("answer", 2.0)
    said, s, _ = took(two)
    assert said.startswith(JSON) and s == pytest.approx(14.0, abs=0.3)


def test_with_nobody_speaking_the_reply_asks_again_beside_it(world, monkeypatch):
    """The race was over at the first word: nothing was asked for 45 s. Now it is open again after a silence no healthy
    answer has, and the silent one stays open."""
    monkeypatch.setattr(D, "_race_leg", timetable((5.0,)))
    free()
    begins(world, "home", 1.0, "freezes")
    script(world, "home", r2=("answer", 1.0))
    said, s, _ = took(world)
    first, second = world.asked("home")[:2]
    assert said == "answer from home" and second["t"] - first["t"] == pytest.approx(1.0 + K._KAME_ASK_AGAIN_S, abs=0.3)
    assert s == pytest.approx(2.0 + K._KAME_ASK_AGAIN_S, abs=0.4)
    assert first["cut"] - first["t"] == pytest.approx(s, abs=0.3), "open until the reply had its answer"


def test_a_silent_one_that_goes_on_is_still_the_answer(two):
    begins(two, "home", 1.0, "goes on", after=20.0)
    two.plan[NEXT] = lambda key, n: LATE
    screen = []
    said, s, _ = took(two, screen=screen)
    assert said == WHOLE and s == pytest.approx(21.0, abs=0.4) and screen[-1] == WHOLE


def test_silent_for_the_quiet_limit_it_is_closed_as_before(two, rows_on):
    begins(two, "home", 1.0, "freezes")
    two.plan[NEXT] = lambda key, n: ("answer", 80.0)
    two.plan["home"] = lambda key, n: LATE
    said, s, _ = took(two)
    assert said == f"answer from {NEXT}" and s == pytest.approx(80.0, abs=0.5)
    frozen = two.asked("home")[0]
    assert frozen["outcome"] == "cut" and frozen["cut"] - frozen["t"] == pytest.approx(46.0, abs=1.5)
    assert [r["kind"] for r in rows_on() if r["outcome"] == "refused"][:1] == ["timeout"]


def test_two_that_freeze_and_a_third_that_answers(world, monkeypatch):
    monkeypatch.setattr(D, "_race_leg", timetable((), (0.0, 0.0)))
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    free()
    world.plan["home"] = lambda key, n: LATE
    begins(world, "home", 1.0, "freezes")
    begins(world, NEXT, 2.0, "freezes")
    world.plan[THIRD] = lambda key, n: ("answer", 9.0)
    said, s, _ = took(world)
    assert said == f"answer from {THIRD}" and s == pytest.approx(9.0, abs=0.4)


def test_a_healthy_answer_closes_the_others_when_it_ends(two, rows_on):
    begins(two, "home", 1.0, "goes on", after=2.0)
    two.plan[NEXT] = lambda key, n: (busy, 2.0)
    said, s, ctx = took(two)
    assert said == WHOLE and s == pytest.approx(3.0, abs=0.3) and ctx["facts"]["attempts"] == 1
    assert len(two.log) == 2, "no request more than before"
    assert not [r for r in two.log if r["outcome"] == "open"]
    assert [r["outcome"] for r in rows_on() if r["entry"] != NEXT_ID] == ["ok"]


def test_plain_text_keeps_its_own_way(two, monkeypatch):
    """A text that is not Agent Zero's own reply is continued where it stopped, by its own model: nobody can take over."""
    monkeypatch.setattr(K, "AIMessage", lambda content: ("ai", content))
    begins(two, "home", 1.0, "goes on", after=3.0, shown="The sky is ", whole="The sky is blue")
    two.plan[NEXT] = lambda key, n: ("answer", 2.0)
    said, s, _ = took(two)
    assert said == "The sky is blue" and s == pytest.approx(4.0, abs=0.3)
    other = two.asked(NEXT)[0]      # nobody has timed it, so it is heard to its first word, as before
    assert other["outcome"] == "cut" and other["cut"] - other["t"] == pytest.approx(2.0, abs=0.2), "not kept to the end"


def test_a_request_on_a_paid_key_is_closed_at_the_first_word(world):
    """Its words cost money: only keys their provider called free are kept open."""
    K.set_fallback_models(NEXT)
    begins(world, "home", 20.0, "goes on", after=4.0)
    world.plan["home"] = world.plan[NEXT] = lambda key, n: LATE
    said, s, _ = took(world)
    assert said == WHOLE and s == pytest.approx(24.0, abs=0.4)
    others = [r for r in world.log if r["outcome"] == "cut"]
    assert others and all(r["cut"] <= 20.4 for r in others), others


def test_the_owners_stop_closes_them_all(two, rows_on):
    begins(two, "home", 1.0, "freezes")
    two.plan[NEXT] = lambda key, n: ("answer", 1.5)

    async def stopped():
        from test_v1_8_2_7_speed_fallback import make_ctx
        ctx, _ = make_ctx(two.home, keys=KEYS)
        ctx.update(identity="google:gemini/home", messages=["hello"])
        K._get_identity_state(ctx["identity"], KEYS)
        task = asyncio.ensure_future(K._kame_carousel(None, ctx))
        await asyncio.sleep(2.0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    two.vt.run(stopped(), limit=60.0)
    assert two.log and not [r for r in two.log if r["outcome"] == "open"]
    assert {r["outcome"] for r in rows_on()} == {"user_stop"}


def test_with_the_silence_watch_off_only_a_break_gives_way(two):
    K.set_answer_quiet(0)
    try:
        begins(two, "home", 1.0, "goes on", after=30.0)
        two.plan[NEXT] = lambda key, n: ("answer", 2.0)
        said, s, _ = took(two)
        assert said == WHOLE and s == pytest.approx(31.0, abs=0.4)
    finally:
        K.set_answer_quiet(None)


def test_a_probe_that_spoke_meanwhile_is_back(two):
    """A busy model asked beside the reply (R6, M4) is heard as before when the reply ends first."""
    ldg = K._kame_ledger_get()
    ldg.refused(D.Refusal(D.MODEL_BUSY, NEXT_ID, "k", ldg.clock() - 5.0), "other", "google")
    begins(two, "home", 1.0, "goes on", after=3.0)
    two.plan[NEXT] = lambda key, n: ("answer", 2.0)
    said, s, _ = took(two)
    two.vt.advance(5.0)
    assert said == WHOLE and s == pytest.approx(4.0, abs=0.3)
    assert two.asked(NEXT) and ldg.model_state(NEXT_ID)["state"] == "ok", "it spoke: it is not busy any more"


def test_on_a_paid_key_an_answer_gone_silent_is_asked_for_again(world):
    """Any provider: one more request, at the moment a silent one gets it there (its model's own late point), not 45 s of
    nothing and then one."""
    K.set_fallback_models(NEXT)
    begins(world, "home", 1.0, "freezes")
    world.plan[NEXT] = lambda key, n: ("answer", 2.0)
    said, s, _ = took(world)
    assert said == f"answer from {NEXT}" and 3.0 + K._KAME_ASK_AGAIN_S <= s <= 16.0, s
    assert len(world.log) == 2, world.log


def test_a_user_who_asked_for_one_request_at_a_time_gets_one(world, monkeypatch):
    monkeypatch.setattr(K, "_kame_legs_cap", lambda: 1)
    K.set_fallback_models(NEXT)
    begins(world, "home", 1.0, "goes on", after=30.0)
    said, s, _ = took(world)
    assert said == WHOLE and s == pytest.approx(31.0, abs=0.4) and len(world.log) == 1


def whole(world, who, at, text="a whole answer"):
    """``who`` answers without streaming a word (a tool call, an answer read at its end)."""
    real = world.serve

    async def serve(name, key, ctx):
        if name != who:
            return await real(name, key, ctx)
        rec = {"t": world.vt.elapsed(), "who": name, "key": key, "outcome": "open", "end": None, "cut": None}
        world.log.append(rec)
        await asyncio.sleep(at)
        rec.update(outcome="answered", end=world.vt.elapsed())
        return (text, "")
    world.serve = serve


@pytest.mark.parametrize("then, text, said, at", [
    ("freezes", "a whole answer", "a whole answer", 4.0),            # it waits for its turn as a begun one does
    ("goes on", "a whole answer", WHOLE, 6.0),
    ("goes on", "", WHOLE, 6.0)])                                    # an empty one is a row, not the end of the reply
def test_an_answer_that_came_whole_waits_too(two, then, text, said, at):
    begins(two, "home", 1.0, then, after=5.0 if text else 2.9)
    whole(two, NEXT, 1.5 if text else 2.0, text)
    K._KAME_COUNTS["stream_drops"] = 0
    if text and then == "goes on":          # written on every second: it never gives way
        begins(two, "home", 1.0, then, after=2.9)
        at = 3.9
    got, s, _ = took(two)
    assert got == said and s == pytest.approx(at if text else 3.9, abs=0.3)


def test_the_users_own_limit_of_waiting_does_not_end_an_answer_that_began(two, monkeypatch):
    monkeypatch.setattr(K, "_KAME_MAX_TOTAL_WAIT_S", 5.0)
    begins(two, "home", 1.0, "goes on", after=20.0)
    two.plan[NEXT] = lambda key, n: LATE
    said, s, _ = took(two)
    assert said == WHOLE and s == pytest.approx(21.0, abs=0.4)


def test_the_next_reply_learns_from_a_refusal_met_meanwhile(two):
    begins(two, "home", 1.0, "goes on", after=2.0)
    two.plan[NEXT] = lambda key, n: (busy, 1.5)
    took(two)
    assert K._kame_ledger_get().model_state(NEXT_ID)["state"] == "busy"
