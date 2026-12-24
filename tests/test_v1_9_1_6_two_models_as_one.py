"""Issue #6 (dark-penguin, 2026-12-24): "there are two models I use as one", Google's two Lite models for memory and utility jobs,
with one key: "just to help me not care about their per-minute and per-day rate limits". The utility model, the other one alone in its
list, one key. Virtual clock, Agent Zero's fakes, no network."""
from __future__ import annotations

import asyncio
import json

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, Refusal, clean, make_ctx  # noqa: F401
from test_v1_9_0_7_decide_wiring import daily, vt, world  # noqa: F401
from test_v1_9_0_9_lanes import lanes, search_memories  # noqa: F401
import kame_engine as K

ONE = KEYS[:1]
A, B = "google:gemini-3.1-flash-lite", "google/gemini-3.5-flash-lite"


def minute(seconds):
    return Refusal("Error code: 429 RESOURCE_EXHAUSTED", 429, json.dumps({"error": {
        "code": 429, "status": "RESOURCE_EXHAUSTED", "message": f"You exceeded your current quota. Please retry in {seconds}s.",
        "details": [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier",
            "quotaDimensions": {"model": "gemini-3.1-flash-lite"}, "quotaValue": "15"}]},
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": f"{seconds}s"}]}}))


@pytest.fixture
def one(world, monkeypatch):
    monkeypatch.setattr(K, "_kame_provider_keys", lambda provider: list(ONE) if provider == "google" else [])
    K.set_utility_fallback_models(B)
    return world


def job(world, pause=0.0):
    """One background job after a pause: what came out, who was asked, and how long it took."""
    asked, took = len(world.log), {}

    async def go():
        await asyncio.sleep(pause)
        ctx, _ = make_ctx(world.home, keys=ONE, call_type="Util")
        ctx.update(identity=A, main_chat=False)
        K._get_identity_state(A, ONE)
        start = world.vt.elapsed()
        out = await search_memories(ctx)
        took["s"] = world.vt.elapsed() - start
        return out
    out = world.vt.run(go(), limit=600.0)
    return out[0], [r["who"] for r in world.log[asked:]], took["s"]


def test_a_minute_limit_hands_the_job_over_at_once_and_the_first_model_comes_back(one):
    one.plan["home"] = lambda key, n: (lambda: minute(40), 0.2) if n == 1 else ("answer", 0.5)
    out, who, s = job(one)
    assert out == f"answer from {B}" and who == ["home", B] and s < 2.0, (out, who, s)
    out, who, s = job(one, pause=5)
    assert out == f"answer from {B}" and who == [B] and s < 1.0, "inside the 40 s the resting model is not asked"
    out, who, s = job(one, pause=60)
    assert out == "answer from home" and who == ["home"], "its minute is over: the utility model leads again"


def test_a_spent_day_stays_on_the_other_model(one):
    one.plan["home"] = lambda key, n: (lambda: daily("gemini-3.1-flash-lite"), 0.2)
    assert job(one)[0] == f"answer from {B}"
    for _ in range(5):
        out, who, s = job(one, pause=60)
        assert out == f"answer from {B}" and who == [B] and s < 1.0, "a spent day is not asked again on each job"


def test_both_in_their_minute_the_job_waits_for_the_one_that_is_back_first(one):
    one.plan["home"] = lambda key, n: (lambda: minute(40), 0.2) if n == 1 else ("answer", 0.5)
    one.plan[B] = lambda key, n: (lambda: minute(12), 0.2) if n == 1 else ("answer", 0.5)
    out, who, s = job(one)
    assert out == f"answer from {B}" and 11.0 < s < 16.0, (out, who, s)
