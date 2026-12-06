"""1.9.0.7 A3: the 1.8.1.2 billing rule and the 1.8.2.7 denial rule under the decision core (plan 1.1: credential and
billing keep today's handling).

* A plan without the service (``usage_not_included``) or a country without the free tier (FAILED_PRECONDITION) is fixed
  by no wait: once every key of every model still in the call said so, the error goes to Agent Zero.
* An empty balance may be topped up: every key rests on the pool's own time and the reply keeps waiting.
* A refused credential is the key's fault: the next key is asked, the key rests, and the reply keeps going.

The old tests hooked the deleted exhaustion sleep (``_kame_sleep_on_exhaustion``); these read what is sent and
raised. A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import pytest

from test_v1_8_2_7_speed_fallback import ID, KEYS, clean, make_ctx  # noqa: F401
from kame_vclock import vt  # noqa: F401
import kame_engine as K


class Refused(Exception):
    def __init__(self, message, status, body):
        super().__init__(message)
        self.status_code, self.body = status, body


def every_key_says(vt, make_error, limit):
    calls = []

    async def attempt(owner, key, ctx):
        calls.append((vt.elapsed(), key))
        raise make_error()

    ctx, _ = make_ctx(attempt)
    try:
        result = vt.run(K._kame_carousel(None, ctx), limit=limit)
    except BaseException as exc:          # noqa: BLE001 - the point is what comes out
        result = exc
    return result, calls


def test_a_plan_without_the_service_is_handed_back_once_every_key_said_so(vt):
    body = {"type": "usage_not_included", "message": "Upgrade to Plus."}
    result, calls = every_key_says(
        vt, lambda: Refused("429 To use Codex with your ChatGPT plan, upgrade to Plus.", 429, body), 600)
    assert isinstance(result, Refused), result
    assert sorted(k for _t, k in calls) == sorted(KEYS), "each key asked once, then the error goes back"


def test_an_empty_balance_keeps_waiting_and_is_never_handed_back(vt):
    body = {"type": "insufficient_quota",
            "message": "You exceeded your current quota, please check your plan and billing details."}
    result, calls = every_key_says(vt, lambda: Refused("429 You exceeded your current quota", 429, body), 600)
    assert isinstance(result, TimeoutError) and not isinstance(result, Refused), result
    assert sorted({k for _t, k in calls}) == sorted(KEYS)
    assert len(calls) <= 2 * len(KEYS), "every key rests on the pool's time: no hammering"


def test_a_refused_key_moves_to_the_next_key_and_the_reply_keeps_going(vt):
    bad = {KEYS[0], KEYS[1]}
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(key)
        if key in bad:
            raise Refused("API key not valid. Please pass a valid API key. API_KEY_INVALID", 400,
                          {"error": {"code": 400, "status": "INVALID_ARGUMENT",
                                     "message": "API key not valid. Please pass a valid API key."}})
        await ctx["response_callback"]("ok", "ok")
        return ("answer", "")

    ctx, _ = make_ctx(attempt)
    K._get_identity_state(ID, KEYS)
    result = vt.run(K._kame_carousel(None, ctx), limit=120)
    assert result[0] == "answer"
    assert calls[-1] not in bad
    state = K._get_identity_state(ID, KEYS)["keys"]
    assert all(state[k]["sick_until"] > 0 for k in bad if k in calls), "each refused key rests"
