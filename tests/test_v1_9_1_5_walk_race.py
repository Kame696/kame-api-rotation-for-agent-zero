"""1.9.1.5 in Agent Zero: another model of the list beside the reply, through the real walk (the core's own rules:
test_v1_9_1_5_race.py; the same shapes in Hermes: ``hermes/tests/test_1_9_1_5_walk_race.py``).

One leaves with the request, the rest of the list when the reply stays silent, all on free keys; the first to speak is the
reply. A model nobody has timed, or one marked busy, is heard to its first word when it loses, as a probe is: so it is
timed, or comes back. It costs the reply nothing: no place, no busy sign. A virtual clock.
"""
from __future__ import annotations

import asyncio

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixtures are used by name)
from test_v1_9_0_7_decide_wiring import HOME, NEXT, NEXT_ID, THIRD, THIRD_ID, busy
from test_v1_9_1_5_walk_fan import (  # noqa: F401
    COPIES, KEYS, LATE, events, free, noted, plain_world, reply, rows_on, script, timetable, vt, world,
)
import kame_decide as D
import kame_engine as K


@pytest.fixture(autouse=True)
def race(world, monkeypatch):
    monkeypatch.setattr(D, "_race_leg", timetable(COPIES, (0.0, 1.0, 1.0)))
    yield


def timed(monkeypatch):
    out = []
    monkeypatch.setattr(K, "_kame_remember_first_word", lambda ctx, ident, r, s: out.append((ident, s)))
    return out


def test_it_is_timed_though_the_reply_came_first(world, monkeypatch, rows_on):
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    free()
    words, judged = timed(monkeypatch), noted(monkeypatch)
    script(world, "home", r1=("answer", 2.0))
    world.plan[NEXT] = world.plan[THIRD] = lambda key, n: ("answer", 4.0)
    t0 = world.vt.elapsed()
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home" and world.vt.elapsed() - t0 < 2.3, "the reply waits for nothing"
    assert [r["outcome"] for r in world.asked(NEXT)] == ["open"], "heard, not cut"
    world.vt.advance(10.0)
    assert (NEXT_ID, pytest.approx(4.0, abs=0.2)) in words, "its own first word, from its own send"
    assert (NEXT_ID, True) in judged
    tries = [r for r in rows_on() if r.get("role") == "try"]
    assert sorted(r["entry"] for r in tries) == sorted([NEXT_ID, THIRD_ID]), "as many as the copies left"
    assert {r["outcome"] for r in tries} == {"lost"}
    assert len([1 for _k, r in events() if "asked beside the reply" in r]) == 1, events()
    assert len([1 for _k, r in events() if "more of your list" in r]) == 1, events()
    assert len([1 for _k, r in events() if "other free keys" in r]) == 1, events()
    assert not [1 for _k, r in events() if "answered again" in r], "it was never away"
    assert ctx["facts"]["attempts"] == 1


def test_it_answers_the_reply_when_it_speaks_first(world, monkeypatch, rows_on):
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    free()
    words = timed(monkeypatch)
    before = K._KH.SPEED_LEDGER.view()["hour"]
    world.plan["home"] = world.plan[THIRD] = lambda key, n: LATE
    world.plan[NEXT] = lambda key, n: ("answer", 0.6)
    t0 = world.vt.elapsed()
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}" and world.vt.elapsed() - t0 < 1.5
    assert (NEXT_ID, pytest.approx(0.6, abs=0.2)) in words
    hour = K._KH.SPEED_LEDGER.view()["hour"]
    assert hour["race"] - before["race"] == 1 and hour["backup"] - before["backup"] == 3
    assert [r["role"] for r in rows_on() if r["outcome"] == "ok"] == ["try"]


def test_its_silence_is_no_busy_sign(world, monkeypatch):
    K.set_fallback_models(NEXT)
    ldg = free()
    judged = noted(monkeypatch)
    script(world, "home", r1=("answer", 2.0))
    world.plan[NEXT] = lambda key, n: LATE
    reply(world)
    assert len(world.asked(NEXT)) == 1
    world.vt.advance(D.PROBE_HEAR_S + 5.0)
    assert (NEXT_ID, False) in judged and ldg.model_state(NEXT_ID)["state"] == "ok"
    assert world.asked(NEXT)[0]["outcome"] == "cut", "closed at its hearing time"


def test_its_refusal_costs_the_reply_nothing(world):
    K.set_fallback_models(NEXT)
    ldg = free()
    script(world, "home", r1=("answer", 2.0))
    world.plan[NEXT] = lambda key, n: (busy, 0.3)
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home" and ctx["facts"]["attempts"] == 1
    assert ldg.model_state(NEXT_ID)["state"] == "busy" and ldg.model_state(HOME)["state"] == "ok"
    assert not [k for k, _r in events() if k in ("switch", "recovery")], events()


def test_a_refusal_heard_after_the_reply_is_its_models_alone(world, rows_on):
    K.set_fallback_models(NEXT)
    ldg = free()
    script(world, "home", r1=("answer", 2.0))
    world.plan[NEXT] = lambda key, n: (busy, 4.0)
    result, _ctx, _ = reply(world)
    assert result[0] == "answer from home"
    world.vt.advance(10.0)
    assert ldg.model_state(NEXT_ID)["state"] == "busy" and ldg.model_state(HOME)["state"] == "ok"
    assert [(r["role"], r["outcome"], r["status"]) for r in rows_on() if r.get("entry") == NEXT_ID] == [
        ("try", "refused", 503)]


def test_an_empty_one_counts_against_it(world, monkeypatch):
    K.set_fallback_models(NEXT)
    free()
    judged, real = noted(monkeypatch), world.serve

    async def serve(who, key, ctx):
        if who != NEXT:
            return await real(who, key, ctx)
        await asyncio.sleep(0.3)
        return ("", "")
    world.serve = serve
    script(world, "home", r1=("answer", 3.0))
    result, _ctx, _ = reply(world)
    assert result[0] == "answer from home" and (NEXT_ID, False) in judged


def test_not_without_free_keys(world):
    K.set_fallback_models(NEXT)
    script(world, "home", r1=("answer", 1.5))
    reply(world)
    assert not world.asked(NEXT)


def test_a_model_marked_busy_comes_back_when_it_answers(world):
    """Unasked it would stay busy for ever; it lost the race, it is heard, and it is no longer busy."""
    K.set_fallback_models(NEXT)
    ldg = free()
    ldg.refused(D.Refusal(D.MODEL_BUSY, NEXT_ID, "k", ldg.clock() - 5.0), "other", "google")
    assert ldg.model_state(NEXT_ID)["state"] == "busy"
    script(world, "home", r1=("answer", 2.0))
    world.plan[NEXT] = lambda key, n: ("answer", 4.0)
    result, _ctx, _ = reply(world)
    assert result[0] == "answer from home"
    world.vt.advance(10.0)
    assert ldg.model_state(NEXT_ID)["state"] == "ok"


def test_on_the_responses_transport_no_other_model_is_asked(world):
    K.set_fallback_models(NEXT)
    free()
    script(world, "home", r1=("answer", 1.5))
    reply(world, kwargs={"a0_responses_function_tools": [{"type": "function"}]})
    assert not world.asked(NEXT)
