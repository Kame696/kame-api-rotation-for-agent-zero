"""1.9.1.6: whose refusal it is. Two readings, the same in the Hermes twins (``test_1_9_1_6_relayed_failure.py`` and
``test_1_9_1_6_model_denied.py``).

An aggregator (OpenRouter's "Provider returned error") relays the failure of the host behind it: the model is busy, no key
is at fault, and only a relayed 400, 404, 413 or 422 speaks of the request (one was asked for ever here).

A denial whose own words name the model closes that model for the key, not the key: with one key and two models, the first
outside the plan, the second model was never asked.
"""
from __future__ import annotations

import types

import pytest

from test_v1_9_0_6_never_stop import ONE_PROVIDER, prov, reply, vt  # noqa: F401  (fixtures are used by name)
from test_v1_8_2_7_speed_fallback import Refusal, clean  # noqa: F401
from test_v1_8_4_3_quiet_guard import NEXT, THIRD
from test_v1_9_0_6_terminal_walk import asked, script
from test_v1_9_0_7_denied_keys import KEYS, M37, M38, _Call, _entries, _Ledger
import kame_engine as K

PLAN_WORDS = [
    (403, "Your plan does not include access to the model gemini-3.8-flash. Upgrade to use this model."),
    (404, "The requested model is not included in your subscription plan."),
    (404, "Function 'a1b2': Not found for account 'c3d4'"),
    # OpenAI's own words; it files both under the code of a mistyped model (community.openai.com/t/1255093, /t/1366731)
    (403, "Project `proj_a1` does not have access to model `gpt-5`"),
    (403, "Your organization must be verified to use the model `gpt-5`. Please go to: https://platform.openai.com"),
]


def relayed(status):
    return Refusal(f"Error code: {status} - Provider returned error", status, {"error": {
        "message": "Provider returned error", "code": status, "metadata": {
            "raw": "deepseek/x:free is temporarily rate-limited upstream. Please retry shortly", "provider_name": "Chutes"}}})


def denied(status, words):
    code = "model_not_found" if "`" in words else status
    return Refusal(f"Error code: {status} - {words}", status, {"error": {"code": code, "message": words}})


@pytest.mark.parametrize("status", [401, 402, 403, 429, 500, 502, 503, 529])
def test_a_relayed_failure_of_the_host_is_a_busy_model(status):
    assert K._kame_kind(relayed(status))[0] == K._KD.MODEL_BUSY


@pytest.mark.parametrize("status", [400, 404, 413, 422])
def test_a_relayed_failure_about_the_request_ends(status):
    assert K._kame_kind(relayed(status))[0] in K._KD.REQUEST_KINDS


@pytest.mark.parametrize("status, words", PLAN_WORDS)
def test_a_plan_without_the_first_model_answers_with_the_second(vt, prov, status, words):
    K.set_fallback_models(ONE_PROVIDER)
    script(prov, vt, {"home": lambda: denied(status, words)})
    result, _ctx, _lines = reply(vt, prov)
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    assert result[0] == f"answer from {NEXT}"
    assert set(asked(prov)) == {"home", NEXT}


@pytest.mark.parametrize("status, words", PLAN_WORDS)
def test_when_every_model_is_denied_the_reply_ends(vt, prov, status, words):
    K.set_fallback_models(ONE_PROVIDER)
    script(prov, vt, {who: (lambda: denied(status, words)) for who in ("home", NEXT, THIRD)})
    result, _ctx, _lines = reply(vt, prov)
    assert isinstance(result, BaseException) and words[:20] in str(result), result
    assert set(asked(prov)) == {"home", NEXT, THIRD}


def test_a_denial_by_name_counts_for_its_model_only():
    named = {(M38, k): K._KAME_ONE_MODEL for k in KEYS}
    assert K._kame_walk_hopeless(_Call(), _entries(), _Ledger(), set(), named) is None
    named.update({(M37, k): K._KAME_ONE_MODEL for k in KEYS})
    assert K._kame_walk_hopeless(_Call(), _entries(), _Ledger(), set(), named) == "every key refused this model"


def test_one_key_and_two_models_is_not_hopeless_after_the_first():
    entries = [types.SimpleNamespace(identity=m, keys=[KEYS[0]]) for m in (M38, M37)]
    said = {(M38, KEYS[0]): K._KAME_ONE_MODEL}
    assert K._kame_walk_hopeless(_Call(), entries, _Ledger(), set(), said) is None
    assert K._kame_walk_hopeless(_Call(), entries, _Ledger(), set(), {(M38, KEYS[0]): 403}) is not None    # a bare one
