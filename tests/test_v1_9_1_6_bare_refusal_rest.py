"""1.9.1.6 (owner points 268, 270; REVIEW D2): the rest after Gemini's bare ``RESOURCE_EXHAUSTED`` is the one the settings say.

By default 30 s, five times, then the owner's ladder shows (32, 64); with "Rest after an unsized throttle" at 0 the ladder he asked
for in 1.8.1.0 runs from 1 s. Hermes' twin: test_1_9_1_6_bare_refusal_rest. Virtual clock, no network."""
from __future__ import annotations

import pytest

from test_v1_9_1_6_review_of_the_walk import OK, chain, said
from test_v1_8_2_7_speed_fallback import Refusal, clean  # noqa: F401  (fixtures are used by name)
from test_v1_9_0_6_never_stop import prov  # noqa: F401
from test_v1_9_1_5_walk_fan import vt, world  # noqa: F401
import kame_engine as K

BARE = said(429, "Resource has been exhausted (e.g. check quota).", status="RESOURCE_EXHAUSTED")


@pytest.mark.parametrize("rest, refusals, waits", [
    (30.0, 1, 30), (30.0, 6, 5 * 30 + 32), (0.0, 1, 1), (0.0, 4, 1 + 2 + 4 + 8),
], ids=["default, once", "default, six in a row", "0, once", "0, four in a row"])
def test_the_rest_the_user_set_is_the_one_kept(vt, prov, monkeypatch, rest, refusals, waits):
    monkeypatch.setattr(K, "_KAME_UNSIZED_THROTTLE_REST_S", rest)
    got, asked = chain(vt, prov, {"home": [BARE] * refusals + [OK]})
    assert not isinstance(got, BaseException) and got[0] == "hi", (got, asked)
    assert waits <= vt.elapsed() <= waits + 1.5 * (refusals + 1), (vt.elapsed(), asked)


TWO_HOURS = said(429, "Rate limit reached for requests. Please try again in 2h0m0s.", type="rate_limit_exceeded")
DAY = said(429, "You exceeded your current quota. Quota exceeded for metric: generate_content_free_tier_requests, limit: 20 "
                "GenerateRequestsPerDayPerProjectPerModel-FreeTier", status="RESOURCE_EXHAUSTED")


@pytest.mark.parametrize("hold", [3600.0, 600.0], ids=["by default, an hour", "ten minutes"])
@pytest.mark.parametrize("refusal", [TWO_HOURS, DAY], ids=["two hours stated", "the day's quota"])
def test_no_key_rests_longer_than_the_users_maximum(vt, prov, monkeypatch, refusal, hold):
    """``max_hold_seconds`` ("no key sits out longer than this, whatever caused the hold"): the walk never read it since 1.9.0.7."""
    monkeypatch.setattr(K, "_KAME_MAX_HOLD_S", K._KAME_MAX_HOLD_S)
    monkeypatch.setattr(K._KD, "MAX_HOLD_S", 3600.0, raising=False)
    K.set_max_hold(hold)
    got, asked = chain(vt, prov, {"home": [refusal, OK]}, limit=20000.0)
    assert not isinstance(got, BaseException) and got[0] == "hi", (got, asked)
    assert vt.elapsed() <= hold + 5.0, (vt.elapsed(), asked)


#: What each provider writes when it states the wait of a per-minute refusal, and the wait in seconds.
STATED = [
    ("OpenAI and Groq, seconds", "Rate limit reached for gpt-5.1. Please try again in 20s.", {}, {}, 20.0),
    ("OpenAI, milliseconds", "Rate limit reached for gpt-5.1 on requests per min. Please try again in 850ms.", {}, {}, 0.85),
    ("Groq, minutes", "Rate limit reached for model `openai/gpt-oss-120b` on tokens per minute (TPM). Please try again in 7m12.5s.", {}, {}, 432.5),
    ("Anthropic and Mistral, the header", "This request would exceed your organization's rate limit.", {}, {"retry-after": "45"}, 45.0),
    ("Codex, a field of the body", "The usage limit has been reached", {"resets_in_seconds": 1260}, {}, 1260.0),
    ("Google, retryDelay", "Resource has been exhausted. \"retryDelay\": \"41s\"", {"status": "RESOURCE_EXHAUSTED"}, {}, 41.0),
]


@pytest.mark.parametrize("words, body, headers, wait", [c[1:] for c in STATED], ids=[c[0] for c in STATED])
def test_the_wait_a_provider_states_is_the_rest_of_its_key(vt, prov, words, body, headers, wait):
    refusal = lambda: Refusal(f"Error code: 429 - {words}", 429,  # noqa: E731
                              {"error": {"code": 429, "message": words, "type": "rate_limit_error", **body}}, headers)
    got, asked = chain(vt, prov, {"home": [refusal, OK]}, limit=5000.0)
    assert not isinstance(got, BaseException) and got[0] == "hi", (got, asked)
    assert wait <= vt.elapsed() <= wait + 5.0, (vt.elapsed(), asked)
