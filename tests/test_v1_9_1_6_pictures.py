"""1.9.1.6 (owner point 264, 2026-12-23: "computer use is very important"): a step of computer use carries pictures.

KAME measured a prompt by its characters, a picture by its encoded size: one screenshot of 250 kB counted as 85,000 tokens,
where a provider counts about 1,000 to 1,600. The number is compared with the size a model once refused as too long, so
after one such refusal every step with pictures was "too big" for that model, for good; and when that was so for every
model of the list the reply ended with KAME's own error, no request sent. Hermes' twin: test_1_9_1_6_pictures.
"""
from __future__ import annotations

import base64

import pytest

import test_v1_9_1_6_review_of_the_walk as R
from test_v1_8_2_7_speed_fallback import Refusal, clean  # noqa: F401  (fixtures are used by name)
from test_v1_9_0_6_never_stop import prov  # noqa: F401
from test_v1_9_1_5_walk_fan import vt  # noqa: F401
import kame_engine as K

SHOT = "data:image/jpeg;base64," + base64.b64encode(bytes(250_000)).decode()


class Said:
    def __init__(self, content):
        self.content = content


LONG, SHORT = [Said("word " * 32_000)], [Said("word " * 8_000)]         # 40,000 and 10,000 tokens


def shots(n):
    return [Said([{"type": "text", "text": "the screen"}, {"type": "image_url", "image_url": {"url": SHOT}}]) for _ in range(n)]


def reply(vt, prov, monkeypatch, plan, messages):
    real = R.make_ctx

    def with_messages(*a, **k):
        ctx, lines = real(*a, **k)
        ctx["messages"] = messages
        return ctx, lines
    with monkeypatch.context() as m:
        m.setattr(R, "make_ctx", with_messages)
        return R.chain(vt, prov, plan)


def test_after_one_too_long_refusal_a_step_with_pictures_still_asks_the_model(vt, prov, monkeypatch):
    got, asked = reply(vt, prov, monkeypatch, {"home": [R.TOO_LONG], "gpt": [R.TOO_LONG]}, LONG)
    assert isinstance(got, Refusal) and sorted(asked) == ["gpt", "home"]
    got, asked = reply(vt, prov, monkeypatch, {"home": [R.OK], "gpt": [R.OK]}, SHORT + shots(5))
    assert not isinstance(got, BaseException) and got[0] == "hi", got
    assert asked == ["home"], "about 18,000 tokens with its five pictures, far under the 40,000 refused"


def test_a_size_never_ends_a_reply_nobody_was_asked_for(vt, prov, monkeypatch):
    reply(vt, prov, monkeypatch, {"home": [R.TOO_LONG], "gpt": [R.TOO_LONG]}, SHORT)
    got, asked = reply(vt, prov, monkeypatch, {"home": [R.TOO_LONG], "gpt": [R.TOO_LONG]}, LONG)
    assert asked, "the size is an estimate: with no model left it is the provider that says no"
    assert "maximum context length" in str(got), "its words are what makes Agent Zero shorten the history"


def test_with_another_model_left_the_one_known_too_small_is_not_asked(vt, prov, monkeypatch):
    reply(vt, prov, monkeypatch, {"home": [R.TOO_LONG], "gpt": [R.OK]}, SHORT)
    got, asked = reply(vt, prov, monkeypatch, {"home": [R.TOO_LONG], "gpt": [R.OK]}, LONG)
    assert not isinstance(got, BaseException) and asked == ["gpt"]


@pytest.mark.parametrize("part", [
    {"type": "image_url", "image_url": {"url": SHOT}}, {"type": "input_image", "image_url": SHOT},
    {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": SHOT.split(",")[1]}},
    {"inline_data": {"mime_type": "image/jpeg", "data": SHOT.split(",")[1]}},
], ids=["chat", "responses", "anthropic", "gemini"])
def test_a_picture_counts_as_a_picture_in_every_wire(clean, part):
    messages = [Said([{"type": "text", "text": "x" * 4_000}, part])]
    tokens, weight = K._kame_prompt_size(messages)
    assert 1_900 <= tokens <= 3_000
    assert weight > 80_000, "what is uploaded beside a request is still its bytes"
    assert K._kame_prompt_size([{"role": "user", "content": "x" * 4_000}])[0] >= 1_000, "a message as a dict too"


#: A model that cannot see, said with a 500 by the local servers (OpenRouter: 404). llama.cpp: tools/server/server-common.cpp and its issue
#: 33823 ("returns 500 instead of 400 for unsupported media input"); Ollama: its issue 10218.
BLIND = [R.said(500, "image input is not supported - hint: if this is unexpected, you may need to provide the mmproj"),
         R.said(500, "Failed to create new sequence: failed to process inputs: this model is missing data required for image input"),
         R.said(404, "No endpoints found that support image input")]


@pytest.mark.parametrize("blind", BLIND, ids=["llama.cpp", "ollama", "openrouter"])
def test_a_model_that_cannot_see_is_not_an_overloaded_one(vt, prov, monkeypatch, blind):
    got, asked = reply(vt, prov, monkeypatch, {"home": [blind], "gpt": [blind]}, SHORT + shots(1))
    assert asked == ["home", "gpt"], "each model once: asking again changes nothing, and it was asked for ever"
    assert str(blind()) in str(got), "the provider's own words go back"
    got, asked = reply(vt, prov, monkeypatch, {"home": [blind], "gpt": [R.OK]}, SHORT + shots(1))
    assert not isinstance(got, BaseException) and asked == ["home", "gpt"]
    got, asked = reply(vt, prov, monkeypatch, {"home": [R.OK], "gpt": [R.OK]}, SHORT)
    assert not isinstance(got, BaseException) and asked == ["home"], "with no picture it is asked first, as before"
