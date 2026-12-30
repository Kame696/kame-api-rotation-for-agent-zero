"""1.9.1.9: the voice says the sentence and nothing else.

His Agent Zero, 2026-12-30: with every sentence sent inside a frame ("Synthesize speech from the TRANSCRIPT only. ..."), the
speech model read the frame aloud in 7 of 25 sentences, short and English ones most. Only the words written down were
compared before, so it had passed. Now the sentence goes as it is, as in Hermes, and a frame only follows when the model
would not speak it ("Hello there." can come back as text, or as an answer with no sound)."""
from __future__ import annotations

import asyncio

import pytest

from test_v1_9_1_8_voice import SOUND, V, google, refusal  # noqa: F401  (fixture, by name)

LINE = "Quer que eu crie o arquivo agora?"
NO_SOUND = {"candidates": [{"finishReason": "OTHER"}]}


def say(g, text=LINE):
    return asyncio.run(g.speak.synthesize_sentences([text]))


def texts(g):
    return [body["contents"][0]["parts"][0]["text"] for _model, _key, body in g.asked]


def test_the_sentence_is_sent_as_it_is(google):  # noqa: F811
    g = google(lambda model, key, n, body: SOUND)
    assert say(g) and texts(g) == [LINE]


@pytest.mark.parametrize("first", ["text", "no sound"])
def test_a_sentence_it_would_not_speak_is_framed_on_the_same_key(google, first):  # noqa: F811
    def answer(model, key, n, body):
        if n > 1:
            return SOUND
        if first == "text":
            raise refusal(400, "Model tried to generate text, but it should only be used for TTS.")
        return NO_SOUND
    g = google(answer)
    assert say(g)
    assert texts(g) == [LINE, V.FRAME + LINE]
    assert len({(model, key) for model, key, _body in g.asked}) == 1, "the sentence, not the key and not the model"
    assert all(at <= V.time.monotonic() for at in V._REST.values()), "no key rests"


def test_a_real_refusal_is_not_framed(google):  # noqa: F811
    def answer(model, key, n, body):
        if n == 1:
            raise refusal(503)
        return SOUND
    g = google(answer)
    assert say(g) and texts(g) == [LINE, LINE] and g.asked[0][1] != g.asked[1][1]
