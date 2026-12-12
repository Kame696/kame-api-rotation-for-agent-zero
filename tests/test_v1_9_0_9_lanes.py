"""1.9.0.9 (decisions/0009, RULES P17): one lane per role.

Before: a background job (Agent Zero's utility model: a chat's name, memory, compression) walked the chat's own
fallback list (``_kame_walk_entries`` -> ``_kame_ladder_raw`` read ``_KAME_FALLBACK_MODELS`` for every call; H10 only
filtered it by quota). Now each lane walks its own list: the chat its ``fallback_models``, the utility its
``utility_fallback_models``; a lane switched off, or a model marked "no fallback", stays on its own keys; a preset may
keep its own lists; a provider embedding model rotates its own keys, never another model.

Virtual clock, Agent Zero's fakes (``test_v1_9_0_7_decide_wiring``). No Agent Zero installation, no network.
"""
from __future__ import annotations

import types

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, clean, make_ctx  # noqa: F401
from test_v1_9_0_7_decide_wiring import HOME, NEXT, Refusal, busy, daily, reply, vt, world  # noqa: F401
import kame_engine as K

LITE = "google:gemini-flash-lite-latest"
CHAT_LIST = "google/gemini-3.5-flash\ngoogle/gemini-3.7-flash"
UTIL_LIST = "google/gemini-2.5-flash-lite"


async def search_memories(ctx):            # a named background job (Agent Zero's own frame name)
    return await K._kame_carousel(None, ctx)


@pytest.fixture(autouse=True)
def lanes(monkeypatch):
    getattr(K, "_KAME_AUX_MEMO", {}).clear()
    K._KAME_AUX_UNBOUNDED = False
    K._KAME_CHAT_IDS.clear()
    yield
    K.set_utility_fallback_models("")
    K.set_utility_fallback("on")
    K.set_no_fallback_models("")
    K.set_preset_lists("")
    getattr(K, "_KAME_AUX_MEMO", {}).clear()
    K._KAME_CHAT_IDS.clear()


def job(world, identity=LITE, limit=600.0):
    ctx, _ = make_ctx(world.home, call_type="Util")
    ctx["identity"] = identity
    ctx["main_chat"] = False
    K._get_identity_state(identity, KEYS)
    try:
        return world.vt.run(search_memories(ctx), limit=limit)
    except BaseException as exc:              # noqa: BLE001 - the point is what comes out
        return exc


def test_a_background_job_never_asks_the_chats_list_even_with_quota_to_spare(world, monkeypatch):
    K.set_fallback_models(CHAT_LIST)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    ledger = K._kame_ledger_get()
    monkeypatch.setattr(ledger, "spare", lambda bucket, keys: 1.0)      # the chat's day is untouched
    result = job(world)
    assert isinstance(result, BaseException), result
    assert {r["who"] for r in world.asked()} == {"home"}, "1.9.0.7 walked the chat's list here (H10)"


def test_a_background_job_walks_the_utilitys_own_list(world):
    K.set_fallback_models(CHAT_LIST)
    K.set_utility_fallback_models(UTIL_LIST)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    result = job(world)
    assert result[0] == f"answer from {UTIL_LIST}", result
    assert not [r for r in world.asked() if "3.5" in r["who"] or "3.7" in r["who"]], world.asked()


def test_the_utility_switch_off_keeps_the_job_on_its_model(world):
    K.set_utility_fallback_models(UTIL_LIST)
    K.set_utility_fallback("off")
    world.plan["home"] = lambda key, n: (busy, 0.2)
    result = job(world)
    assert isinstance(result, BaseException), result
    assert {r["who"] for r in world.asked()} == {"home"}


def test_the_chat_never_walks_the_utilitys_list(world):
    K.set_fallback_models(NEXT)
    K.set_utility_fallback_models(UTIL_LIST)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}"
    assert not world.asked(UTIL_LIST), "the utility's list is not the chat's"


def test_a_model_marked_no_fallback_stays_on_its_keys(world):
    K.set_fallback_models(NEXT)
    K.set_no_fallback_models("google/gemini-3.6-flash")
    world.plan["home"] = lambda key, n: (lambda: daily("gemini-3.6-flash"), 0.2) if key == KEYS[0] else ("answer", 0.5)
    result, _ctx, _ = reply(world)
    assert result[0] == "answer from home", "its next key answers"
    assert not world.asked(NEXT), "never its list"
    assert K._kame_pinned(HOME) and not K._kame_pinned("google:gemini-3.5-flash")


def test_the_same_model_in_both_lanes_shares_its_keys_facts(world):
    """The utility list names the chat's own list model: a key that model refused for the day in the chat is not asked
    for it again by the background job (one ledger per model and key; RULES P6: only the refusing model rests)."""
    K.set_fallback_models(NEXT)
    K.set_utility_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    world.plan[NEXT] = lambda key, n: (lambda: daily("gemini-3.5-flash"), 0.2) if key == KEYS[0] else ("answer", 0.5)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}"
    world.log.clear()
    result = job(world, identity="google:gemini-flash-lite-latest")
    assert result[0] == f"answer from {NEXT}", result
    assert all(r["key"] != KEYS[0] for r in world.asked(NEXT)), "the key the chat saw spent is not asked again"


def test_a_preset_keeps_its_own_lists():
    K.set_fallback_models(CHAT_LIST)
    K.set_utility_fallback_models(UTIL_LIST)
    K.set_preset_lists({"Cheap": {"main": "openai/gpt-calm", "utility": ""}})
    cheap = K.lane_lists("cheap")
    assert [e["identity"] for e in cheap["main"]] == ["openai:gpt-calm"]
    assert cheap["utility"] == [], "an empty list saved for a preset is the preset's choice"
    plain = K.lane_lists("Balanced")
    assert [e["identity"] for e in plain["main"]] == ["google:gemini-3.5-flash", "google:gemini-3.7-flash"]
    assert [e["identity"] for e in plain["utility"]] == ["google:gemini-2.5-flash-lite"]
    assert K.parse_preset_lists("not json") == {}


# -- the embedding lane --------------------------------------------------------------------------------------------

class Embedder:
    """Agent Zero's ``LiteLLMEmbeddingWrapper`` shape: ``model_name``, ``kwargs`` with its one key, ``embed``."""
    asked: list = []
    plan = {}

    def __init__(self):
        self.model_name = "google/gemini-embedding-001"
        self.kwargs = {"api_key": KEYS[0]}

    def embed(self, inputs):
        key = self.kwargs.get("api_key")
        Embedder.asked.append((self.model_name, key))
        what = Embedder.plan.get(key, "answer")
        if what != "answer":
            raise what()
        return [[0.1, 0.2] for _ in inputs]


@pytest.fixture
def embedder(monkeypatch):
    monkeypatch.setattr(K, "_kame_provider_keys", lambda provider: list(KEYS) if provider == "google" else [])
    Embedder.asked, Embedder.plan = [], {}
    K._KAME_EMBED_REST.clear()
    K._KAME_EMBED_USE.clear()
    K._kame_bind_owned(Embedder, "embed", K._kame_embed_factory)
    yield Embedder
    K._kame_unbind_owned(Embedder)
    K._KAME_EMBED_REST.clear()
    K._KAME_EMBED_USE.clear()


def test_an_embedding_key_out_of_quota_moves_to_the_next_key_of_the_same_model(embedder):
    embedder.plan[KEYS[0]] = lambda: daily("gemini-embedding-001")
    out = Embedder().embed(["a", "b"])
    assert out == [[0.1, 0.2], [0.1, 0.2]]
    assert [m for m, _k in embedder.asked] == ["google/gemini-embedding-001"] * 2, "never another model"
    assert embedder.asked[1][1] != KEYS[0]
    # the refused key rests for this model: the next call starts on another key
    embedder.asked.clear()
    Embedder().embed(["c"])
    assert embedder.asked[0][1] != KEYS[0]


def test_an_embedding_request_fault_is_raised_at_once(embedder):
    embedder.plan[KEYS[0]] = lambda: Refusal("Error code: 400 - bad input", 400, {"error": {"code": 400}})
    with pytest.raises(Exception):
        Embedder().embed(["a"])
    assert len(embedder.asked) == 1, "a request fault is not asked of every key"


def test_every_embedding_key_refused_raises_after_one_pass(embedder):
    for k in KEYS:
        embedder.plan[k] = busy
    with pytest.raises(Exception):
        Embedder().embed(["a"])
    assert len(embedder.asked) == len(KEYS), "one pass over its own keys, no model switch, no wait"


def test_current_settings_reports_the_preset_lists_and_they_read_back():
    """1.9.0.9: `/kame` and the settings page read `current_settings()`; the lane settings are all in it, and the
    preset lists it reports parse back to the same entries."""
    import json

    import kame_engine as KE
    KE.set_preset_lists(json.dumps({"Fast": {"main": "google/gemini-3.8-flash\ngroq/b", "utility": ""}}))
    try:
        now = KE.current_settings()
        for name in ("utility_fallback_models", "utility_fallback", "no_fallback_models", "preset_lists"):
            assert name in now, name
        assert KE.parse_preset_lists(now["preset_lists"]) == KE._KAME_PRESET_LISTS
        assert [e["identity"] for e in KE._KAME_PRESET_LISTS["fast"]["main"]] == ["google:gemini-3.8-flash", "groq:b"]
    finally:
        KE.set_preset_lists("")
