"""1.9.0.7 A5 (plan H10 on Agent Zero): background jobs keep off the chat's quota buckets.

The owner's logs (study, "Own-initiative checks" 2): the title job's model timed out and Hermes sent the job down the
chat's own list, where it spent chat-model requests. Now, before the core ranks anything, a background call's
candidates are filtered (plan H10, as the Hermes port reads it):

* a cosmetic job (the chat's name) runs on its own model and on entries whose quota bucket is not one of the chat's
  (the chat's buckets: its main model and every entry of KAME's list, so on Agent Zero that is its own model alone);
  it may ask one more key of its own model (the same bucket) when the first is silent past the model's usual time,
  within its 3 requests;
* an important job (memory, a document, vision) runs on its own model first; another entry of the list only when its
  bucket is not the chat's, or the chat's bucket still has half its day (or nothing is known of it);
* compression never changes model (0025 D6).

The calls run inside functions named like Agent Zero's own (that is how KAME names a job), on a virtual clock. No
Agent Zero, no network.
"""
from __future__ import annotations

import asyncio

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, clean, make_ctx  # noqa: F401
from test_v1_9_0_7_decide_wiring import Refusal, busy, vt, world  # noqa: F401  (fixtures are used by name)
import kame_engine as K

LITE = "google:gemini-flash-lite-latest"
CHAT_LIST = "google/gemini-3.6-flash\ngoogle/gemini-3.5-flash"
OFF_CHAT = "google/gemini-2.5-flash-lite"


async def generate_name(ctx):
    return await K._kame_carousel(None, ctx)


async def call_utility_model(ctx):        # a named job of its own: an important one (memory, documents)
    return await K._kame_carousel(None, ctx)


async def search_memories(ctx):
    return await K._kame_carousel(None, ctx)


async def summarize_messages(ctx):
    return await K._kame_carousel(None, ctx)


@pytest.fixture(autouse=True)
def budgets(monkeypatch):
    getattr(K, "_KAME_AUX_MEMO", {}).clear()
    monkeypatch.delenv("KAME_AUX_UNBOUNDED", raising=False)
    K._KAME_AUX_UNBOUNDED = False
    K._KAME_CHAT_IDS.clear()
    yield
    K.set_utility_fallback_models("")
    getattr(K, "_KAME_AUX_MEMO", {}).clear()
    K._KAME_CHAT_IDS.clear()


def job(world, runner, identity=LITE, limit=600.0):
    ctx, _ = make_ctx(world.home, call_type="Util")
    ctx["identity"] = identity
    ctx["main_chat"] = False
    K._get_identity_state(identity, KEYS)
    try:
        return world.vt.run(runner(ctx), limit=limit)
    except BaseException as exc:              # noqa: BLE001 - the point is what comes out
        return exc


def test_a_title_on_a_busy_lite_model_never_reaches_a_chat_list_model(world):
    K.set_fallback_models(CHAT_LIST)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    result = job(world, generate_name)
    assert isinstance(result, K.KameAuxTimeout), result
    assert {r["who"] for r in world.asked()} == {"home"}, "no request on a chat-list model"


def test_a_title_on_the_chats_own_model_runs_there_and_never_walks_the_list(world):
    """Agent Zero's utility model is often the chat's own model: a title there is asked there (1.9.0.6 kept), never
    stopped for it, and never sent down the list."""
    K.set_fallback_models(CHAT_LIST)
    world.plan["home"] = lambda key, n: ("answer", 0.5)
    result = job(world, generate_name, identity="google:gemini-3.5-flash")     # a model of the chat's list
    assert result[0] == "answer from home"
    world.log.clear()
    getattr(K, "_KAME_AUX_MEMO", {}).clear()
    world.plan["home"] = lambda key, n: (busy, 0.2)
    result = job(world, generate_name, identity="google:gemini-3.5-flash")
    assert isinstance(result, K.KameAuxTimeout), result
    assert {r["who"] for r in world.asked()} == {"home"}, "no request on a model of the list"


def test_a_lite_model_hanging_answers_through_its_second_key_before_the_30_s_budget(world):
    world.plan["home"] = lambda key, n: ("answer", 300.0) if n == 1 else ("answer", 1.0)
    result = job(world, generate_name)
    assert result[0] == "answer from home", result
    first, second = world.asked("home")[:2]
    assert second["key"] != first["key"], "the same bucket, another key"
    assert second["end"] < 30.0
    assert len(world.asked("home")) <= 3, "within its 3 requests"


# 1.9.0.9 (RULES P17, the owner's order of 2026-12-07: "that behavior is removed"): a background job no longer walks
# the chat's list; it walks the utility's own list. The two tests below keep H10's sharing rule where the user put the
# chat's models in the utility's list too, so their lists moved from `fallback_models` to `utility_fallback_models`
# (the chat's list stays, so its buckets are still the chat's).
def test_an_important_job_leaves_a_chat_bucket_alone_while_its_day_is_short(world, monkeypatch):
    K.set_fallback_models(f"{CHAT_LIST}\n{OFF_CHAT}")
    K.set_utility_fallback_models(f"{CHAT_LIST}\n{OFF_CHAT}")
    world.plan["home"] = lambda key, n: (busy, 0.2)
    world.plan[OFF_CHAT] = lambda key, n: ("answer", 0.5)
    ledger = K._kame_ledger_get()
    real = ledger.spare
    chat = {ledger.bucket_of("google:gemini-3.6-flash"), ledger.bucket_of("google:gemini-3.5-flash")}
    monkeypatch.setattr(ledger, "spare", lambda bucket, keys: 0.3 if bucket in chat else real(bucket, keys))
    result = job(world, search_memories)
    assert result[0] == f"answer from {OFF_CHAT}"
    assert not [r for r in world.asked() if "3.6" in r["who"] or "3.5" in r["who"]], world.asked()


def test_an_important_job_may_use_a_chat_bucket_with_half_its_day_left(world, monkeypatch):
    K.set_fallback_models(CHAT_LIST)
    K.set_utility_fallback_models(CHAT_LIST)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    ledger = K._kame_ledger_get()
    monkeypatch.setattr(ledger, "spare", lambda bucket, keys: 0.6)
    result = job(world, search_memories)
    assert result[0].startswith("answer from google/gemini-3.")


def test_compression_never_changes_model(world):
    K.set_fallback_models(f"{CHAT_LIST}\n{OFF_CHAT}")
    calls = {"n": 0}

    def plan(key, n):
        calls["n"] += 1
        return (busy, 0.2) if calls["n"] <= 2 else ("answer", 0.5)
    world.plan["home"] = plan
    token = K._KAME_CALL_CONTEXT.set("Compress")
    try:
        result = job(world, summarize_messages)
    finally:
        K._KAME_CALL_CONTEXT.reset(token)
    assert not isinstance(result, BaseException), result
    assert {r["who"] for r in world.asked()} == {"home"}
