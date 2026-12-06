"""1.9.0.7 A1: Google's "Explicit caching is not supported for models/..." 400 is a cache refusal.

The owner's Agent Zero, 2026-11-27/28: 15 of 15 replies that started on gemini-4-hydrogen ended in this 400 (litellm
``vertex_ai_context_caching``), because ``_kame_is_cache_refusal`` knew only ``cachedcontent`` and ``cachecontrol``: the
cache was never switched off for hydrogen and the 400 was "terminal". Now the call is sent again once, on the same key,
without the cache, and the model is remembered (``no-explicit-cache.json``) so the next call asks no cache. A reply
whose thoughts reached the page before the 400 (no visible text) is the same case (plan 7.10).

No Agent Zero, no network.
"""
from __future__ import annotations

import asyncio
import json

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, Refusal, clean  # noqa: F401
import kame_engine as K
import kame_journal as J

HYDROGEN = "google:gemini/gemini-4-hydrogen"
OWNER_TEXT = "Explicit caching is not supported for models/gemini-4-hydrogen."
#: the owner's refusals.jsonl row (2026-11-27 12:24:29), keys removed: litellm's wording around Google's JSON
OWNER_MESSAGE = ("litellm.BadRequestError: GeminiException BadRequestError - {\n  \"error\": {\n    \"code\": 400,\n"
                 f"    \"message\": \"{OWNER_TEXT}\",\n    \"status\": \"INVALID_ARGUMENT\"\n  }}\n}}")


def owner_400():
    body = {"error": {"code": 400, "message": OWNER_TEXT, "status": "INVALID_ARGUMENT"}}
    return Refusal(OWNER_MESSAGE, 400, body=json.dumps(body))


@pytest.fixture(autouse=True)
def calm(clean, tmp_path, monkeypatch):
    monkeypatch.setenv("KAME_DATA_DIR", str(tmp_path))
    K.set_prompt_caching("auto")
    K._kame_cache_forget()
    yield
    K.set_prompt_caching("auto")
    K._kame_cache_forget()


def make(outcomes, progress=None, identity=HYDROGEN, on_call=None):
    """A ctx whose host call records the key and the explicit_caching it was given."""
    calls = []

    async def orig(self, **kw):
        calls.append((kw["api_key"], kw["explicit_caching"]))
        if on_call is not None:
            on_call(len(calls))
        out = outcomes.pop(0) if outcomes else "ok"
        if isinstance(out, BaseException):
            raise out
        return out

    ctx = {"identity": identity, "orig": orig, "kwargs": {}, "retry_knobs": {}, "messages": ["x"],
           "response_callback": None, "reasoning_callback": None, "tokens_callback": None,
           "rate_limiter_callback": None, "explicit_caching": True,
           "progress": progress if progress is not None else {"any": False, "reasoning": False}}
    return ctx, calls


def go(ctx, key=KEYS[0]):
    return asyncio.run(K._kame_attempt_delegated(None, key, ctx))


def test_the_owners_text_is_a_cache_refusal():
    assert K._kame_is_cache_refusal(owner_400())
    # the plain words, as another SDK might carry them
    assert K._kame_is_cache_refusal(Refusal("400 Explicit caching is not supported for models/gemini-x.", 400))
    assert K._kame_is_cache_refusal(Refusal("400 Caching is not supported for this model", 400))


def test_a_400_that_does_not_name_the_cache_is_not_one():
    assert not K._kame_is_cache_refusal(Refusal("400 thinking config is not supported for this model", 400))
    assert not K._kame_is_cache_refusal(Refusal("400 Request contains an invalid argument.", 400))
    # a 5xx is never a cache refusal, whatever it says
    assert not K._kame_is_cache_refusal(Refusal("503 explicit caching is not supported", 503))


def test_the_owners_400_is_answered_on_the_same_key_without_the_cache():
    ctx, calls = make([owner_400()])
    assert go(ctx) == "ok"
    assert calls == [(KEYS[0], True), (KEYS[0], False)]
    # nothing was marked on the key: no failure, no rest
    assert not [e for e in J.EVENTS.recent(50) if e.get("kind") in ("failure", "rest")]
    said = [e for e in J.EVENTS.recent(50) if e.get("kind") == "cache_off"]
    assert len(said) == 1


def test_hydrogen_is_remembered_and_the_next_call_asks_no_cache(tmp_path):
    ctx, _ = make([owner_400()])
    go(ctx)
    assert K._kame_cache_remembered(HYDROGEN)
    data = json.loads((tmp_path / "no-explicit-cache.json").read_text(encoding="utf-8"))
    assert HYDROGEN in data
    ctx2, calls2 = make([])
    assert go(ctx2) == "ok"
    assert calls2 == [(KEYS[0], False)]
    # and after a restart of the process (the file is read again)
    K._kame_cache_forget(keep_file=True)
    ctx3, calls3 = make([])
    go(ctx3)
    assert calls3 == [(KEYS[0], False)]


def test_thoughts_shown_then_the_400_behave_the_same():
    """Plan 7.10: the thoughts on the page are not an answer; the cache-free call is still made, on the same key."""
    progress = {"any": False, "reasoning": True}
    ctx, calls = make([owner_400()], progress=progress)
    assert go(ctx) == "ok"
    assert calls == [(KEYS[0], True), (KEYS[0], False)]
    assert K._kame_cache_remembered(HYDROGEN)


def test_visible_text_then_the_400_is_still_not_repeated_here():
    """Text reached the page: the call is not repeated inside the attempt (the carousel's stitch owns that case)."""
    ctx, calls = make([owner_400()], progress={"any": True, "reasoning": False})
    with pytest.raises(Refusal):
        go(ctx)
    assert calls == [(KEYS[0], True)]
    assert not K._kame_cache_remembered(HYDROGEN)
