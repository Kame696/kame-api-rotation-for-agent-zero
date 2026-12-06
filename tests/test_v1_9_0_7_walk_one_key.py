"""1.9.0.7 decisions/0006 in the Agent Zero walk: one key, a reply that says nothing, on the virtual clock.

decisions/0004 kept as a known cost that a one-key user whose request says nothing before its first word gets no
second request (L8 keeps every leg on a key of its own, S1's too), so the reply waited for the dead-connection
ceiling, at least 600 s; 1.9.0.6 sent one. Now S1 sends its one stall request on the call's own key when no model is
usable without it: the next model of the list, else the same model again, at the stall point (on a reused key the late
point itself, decisions/0007: cold, 12 s), once per reply, and the first to answer is shown. The core decides it
(``test_v1_9_0_7_decide_one_key`` runs Hermes' tests on this port's copy); these prove the Agent Zero walk sends it on
the one key.

A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, make_ctx
from test_v1_9_0_7_decide_wiring import HOME, NEXT, settings_back, vt, world  # noqa: F401 (fixtures by name)
from test_v1_9_0_7_walk_refused_copies import clean_pool  # noqa: F401 (autouse: no key rest left by another test)
import kame_decide as D
import kame_engine as K

ONE = KEYS[:1]
STALL_AT = D.REUSE_STALL_X * D.COLD_LATE_S


@pytest.fixture
def one_key(world, monkeypatch):
    monkeypatch.setattr(K, "_kame_provider_keys", lambda provider: list(ONE) if provider == "google" else [])
    return world


def reply_on_one_key(world, limit=3600.0):
    ctx, _lines = make_ctx(world.home, keys=ONE)
    ctx["identity"] = HOME
    ctx["messages"] = ["hello"]
    K._get_identity_state(HOME, ONE)
    try:
        return world.vt.run(K._kame_carousel(None, ctx), limit=limit)
    except BaseException as exc:            # noqa: BLE001 - the point is what comes out
        return exc


def test_one_key_and_one_model_asks_it_again_on_that_key_at_the_stall_point(one_key, settings_back):
    one_key.plan["home"] = lambda key, n: ("answer", 120.0) if n == 1 else ("answer", 1.0)
    result = reply_on_one_key(one_key)
    assert result[0] == "answer from home"
    asked = one_key.asked("home")
    assert [r["key"] for r in asked] == [ONE[0], ONE[0]], one_key.log
    assert [r["outcome"] for r in asked] == ["cut", "answered"], "the second request answered, the silent one is cut"
    assert asked[1]["t"] - asked[0]["t"] == pytest.approx(STALL_AT, abs=0.5), one_key.log


def test_one_key_and_a_list_asks_the_next_model_on_that_key_at_the_stall_point(one_key, settings_back):
    K.set_fallback_models(NEXT)
    one_key.plan["home"] = lambda key, n: ("answer", 120.0)
    one_key.plan[NEXT] = lambda key, n: ("answer", 1.0)
    result = reply_on_one_key(one_key)
    assert result[0] == f"answer from {NEXT}"
    assert [(r["who"], r["key"]) for r in one_key.asked()] == [("home", ONE[0]), (NEXT, ONE[0])], one_key.log
    assert one_key.asked(NEXT)[0]["t"] - one_key.asked("home")[0]["t"] == pytest.approx(STALL_AT, abs=0.5)


def test_one_key_sends_one_stall_request_per_reply(one_key, settings_back):
    one_key.plan["home"] = lambda key, n: ("answer", 120.0)
    result = reply_on_one_key(one_key)
    assert result[0] == "answer from home"       # the first silent request's own answer, at 120 s
    assert len(one_key.asked("home")) == 2, one_key.log
