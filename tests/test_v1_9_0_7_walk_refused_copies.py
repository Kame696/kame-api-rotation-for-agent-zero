"""1.9.0.7: the Agent Zero walk tells the core of a refusal while the request is still in the call's state.

STATE 70 (the owner's live first turn, checkpoint 69): a lead or leg refused within FAST_REFUSAL_S, and a quota refusal
however long it took (2026-12-03), is not one of the call's copies (L5). The core reads that off the leg in
``CallState.refused``; the walk took the leg out first, so in Agent Zero every such refusal stayed a copy and the next
model's leg waited for the 60 s copy window, as before STATE 70. Hermes' walk always reported with the leg in place.

A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import pytest

from test_v1_9_0_7_decide_wiring import busy, daily, reply, vt, world  # noqa: F401 (fixtures by name)
import kame_decide as D
import kame_engine as K

L1, L2 = "google/gemini-3.8-flash", "google/gemini-3.7-flash"


@pytest.fixture(autouse=True)
def clean_pool(monkeypatch):
    """No key rests at the start: the virtual clock starts at the same second in every test, so a rest another test
    left (a 503's) would still run and the reply would start on another key."""
    monkeypatch.setattr(K, "_KAME_KEY_HEALTH", {})


def test_a_fast_503_of_the_main_is_no_copy_and_the_silent_next_model_gets_its_leg_at_the_late_point(world):
    K.set_fallback_models(f"{L1}\n{L2}")
    world.plan["home"] = lambda key, n: (busy, 1.0)
    world.plan[L1] = lambda key, n: ("answer", 120.0)
    world.plan[L2] = lambda key, n: ("answer", 1.0)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {L2}"
    l1, l2 = world.asked(L1)[0], world.asked(L2)[0]
    assert l2["t"] - l1["t"] == D.COLD_LATE_S, world.log        # not 60 s after the main's request


def test_a_slow_daily_refusal_of_the_main_is_no_copy_and_the_next_model_races_its_next_key_at_once(world):
    K.set_fallback_models(L1)
    world.plan["home"] = lambda key, n: ((lambda: daily("gemini-3.6-flash")), 8.0) if n == 1 else ("answer", 1.0)
    world.plan[L1] = lambda key, n: ("answer", 120.0)
    result, _ctx, _ = reply(world)
    assert result[0] == "answer from home"
    first, second = world.asked("home")[:2]
    assert second["key"] != first["key"]
    assert second["t"] - first["end"] <= 0.05, world.log        # the main's next key at once
    # D1: the next model races it at once; counted as a copy, the refused request held it to 60 s after the first
    assert world.asked(L1)[0]["t"] - first["end"] <= 0.05, world.log
