"""1.9.1.6: the model wrote something the provider could not read, and the provider said so with a 400 (Google's "Model
generated a malformed response", Groq's ``failed_generation``). The next model answers at once; with no other left the
same one is asked once more, never a third time. The Hermes twin (``test_1_9_1_6_broken_answer.py``) has the sources.
"""
from __future__ import annotations

import pytest

from test_v1_9_0_6_never_stop import ONE_PROVIDER, prov, reply, vt  # noqa: F401  (fixtures are used by name)
from test_v1_8_2_7_speed_fallback import Refusal, clean  # noqa: F401
from test_v1_8_4_3_quiet_guard import NEXT
from test_v1_9_0_6_terminal_walk import asked, script
import kame_engine as K

GOOGLE = "Model generated a malformed response that could not be parsed. Please retry the request."
GROQ = {"message": "Failed to call a function. Please adjust your prompt. See 'failed_generation' for more details.",
        "type": "invalid_request_error", "code": "tool_use_failed", "failed_generation": "<function=x>{context length"}


def broken(body=None, status=400):
    error = body or {"code": 400, "status": "INVALID_ARGUMENT", "message": GOOGLE}
    return Refusal(f"litellm.BadRequestError: {error['message']}", status, {"error": error})


@pytest.mark.parametrize("body", [None, GROQ])
def test_the_providers_words_for_a_broken_answer(body):
    assert K._kame_kind(broken(body))[0] == K._KD.BROKEN_ANSWER
    assert K._kame_kind(broken(body, None))[0] == K._KD.BROKEN_ANSWER                  # an error inside the stream
    assert K._kame_kind(broken(body, 429))[0] != K._KD.BROKEN_ANSWER


def test_a_broken_request_is_still_the_requests_fault():
    assert K._kame_kind(broken({"code": 400, "message": "Invalid JSON payload received."}))[0] == K._KD.REQUEST_FAULT


@pytest.mark.parametrize("body", [None, GROQ])
def test_one_model_answers_at_the_second_request(vt, prov, body):
    left = [1]

    def once():
        return broken(body)
    script(prov, vt, {"home": once})
    inner = prov.serve

    async def serve(who, ctx):
        if not left[0]:
            prov.serve = original
            return await original(who, ctx)
        left[0] -= 1
        return await inner(who, ctx)
    original = type(prov).serve.__get__(prov)
    prov.serve = serve
    result, _ctx, _lines = reply(vt, prov)
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    assert asked(prov) == ["home", "home"]


def test_one_model_that_always_breaks_ends_after_two_requests(vt, prov):
    script(prov, vt, {"home": broken})
    result, _ctx, _lines = reply(vt, prov)
    assert isinstance(result, BaseException) and "malformed response" in str(result)
    assert asked(prov) == ["home", "home"]


def test_with_a_list_the_next_model_answers_at_once(vt, prov):
    K.set_fallback_models(ONE_PROVIDER)
    script(prov, vt, {"home": broken})
    result, _ctx, _lines = reply(vt, prov)
    assert result[0] == f"answer from {NEXT}"
    assert asked(prov).count("home") == 1
