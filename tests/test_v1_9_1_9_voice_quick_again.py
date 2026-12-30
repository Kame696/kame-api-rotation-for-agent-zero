"""1.9.1.9: a recording is not lost to the silence of the models behind the quick one (both ports; Hermes:
``test_1_9_1_9_voice_quick_again.py``, with what the owner's Agent Zero did on 2026-12-30 08:53:47)."""
from __future__ import annotations

import asyncio
import time

from test_v1_9_1_8_voice import HEARD, K, V, WEBM, google, refusal  # noqa: F401

REST = ["gemini-helium", "gemini-4-hydrogen", "gemini-3.8-flash"]


def heard(google, monkeypatch, busy, silent):  # noqa: F811
    """One recording: the quick model refuses its first ``busy`` requests, the ``silent`` ones say nothing for 2 s."""
    monkeypatch.setattr(K, "_kame_primary_identity", lambda: "google:gemini/gemini-helium")
    monkeypatch.setattr(K, "lane_lists", lambda preset="": {K.LANE_MAIN: [{"identity": f"google:{name}"} for name in REST[1:]]})
    left = [busy]

    def answer(model, key, n, body):
        if model == V.LISTEN_MODEL:
            left[0] -= 1
            if left[0] >= 0:
                raise refusal(503)
        if model in silent:
            time.sleep(2.0)
        return HEARD
    g, began = google(answer), time.monotonic()
    hear_done = []

    async def go():
        hear_done.append(((await g.listen.transcribe(WEBM))["text"], time.monotonic() - began))
    asyncio.run(go())
    text, took = hear_done[0]
    return text, [a[0] for a in g.asked], took, g


def test_the_quick_model_is_asked_again_beside_a_silent_one(google, monkeypatch):  # noqa: F811
    text, asked, took, g = heard(google, monkeypatch, busy=1, silent=REST)
    assert text == "Bom dia" and asked == [V.LISTEN_MODEL, REST[0], V.LISTEN_MODEL] and took < 1.5
    assert g.asked[0][1] != g.asked[2][1], "on another key"


def test_an_overloaded_quick_model_does_not_take_every_turn(google, monkeypatch):  # noqa: F811
    text, asked, _took, _g = heard(google, monkeypatch, busy=9, silent=REST[:2])
    assert text == "Bom dia" and asked == [V.LISTEN_MODEL, REST[0], V.LISTEN_MODEL, REST[1], V.LISTEN_MODEL, REST[2]]


def test_three_silent_models_do_not_stop_the_asking(google, monkeypatch):  # noqa: F811
    text, asked, took, _g = heard(google, monkeypatch, busy=0, silent=[V.LISTEN_MODEL, *REST[:2]])
    assert text == "Bom dia" and asked == [V.LISTEN_MODEL, *REST] and took < 1.8


def test_the_main_model_is_asked_by_its_own_name(google, monkeypatch):  # noqa: F811
    """LiteLLM's route ("gemini/gemini-helium") in the address was a 404: the user's main model never helped the voice."""
    monkeypatch.setattr(K, "_kame_primary_identity", lambda: "google:gemini/gemini-helium")
    monkeypatch.setattr(K, "lane_lists", lambda preset="": {K.LANE_MAIN: [{"identity": "google:gemini-helium"}, {"identity": "google:gemini-3.8-flash"}]})
    V.bind(K)
    assert V._listen_models() == [V.LISTEN_MODEL, "gemini-helium", "gemini-3.8-flash"]


def test_the_places_of_one_recording_are_the_same_in_both_ports():
    """Five at 4.9 s each fill its 30 s; more would only spend keys."""
    assert V.MOST_OUT == 5
