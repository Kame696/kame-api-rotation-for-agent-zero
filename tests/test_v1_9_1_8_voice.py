"""1.9.1.8 (the owner, 2026-12-29): Agent Zero listens and speaks on the user's Gemini keys, quick, without loading the computer."""
from __future__ import annotations

import asyncio
import base64
import io
import sys
import time
import types
import wave

import pytest

from test_v1_9_1_6_awareness import K

V = K._KVOICE
KEYS = ["AIza-one", "AIza-two", "AIza-three"]
WEBM = base64.b64encode(b"\x1a\x45\xdf\xa3" + b"x" * 4000).decode()
HEARD = {"candidates": [{"content": {"parts": [{"text": " Bom dia "}]}}]}
SOUND = {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(b"\x01\x02" * 2400).decode()}}]}}]}


class Said:
    def __init__(self, status, message="busy"):
        self.status_code, self.message, self.headers, self.text = status, message, {}, message

    def json(self):
        return {"error": {"code": self.status_code, "message": self.message}}


def refusal(status, message="This model is currently experiencing high demand."):
    return V._Refusal(Said(status, message))


@pytest.fixture
def google(monkeypatch):
    """The two local engines of Agent Zero as loaded modules, three keys, and a scripted Google."""
    asked = []

    async def local(*_a, **_k):
        asked.append(("local", "", None))
        return {"text": "local"}

    listen = types.ModuleType(V.LISTEN_AT)
    listen.transcribe, listen.get_config, listen.loaded = local, lambda: {"language": "pt"}, ""
    listen.get_loaded_model_name = lambda: listen.loaded
    speak = types.ModuleType(V.SPEAK_AT)
    speak.synthesize_sentences = local
    monkeypatch.setitem(sys.modules, V.LISTEN_AT, listen)
    monkeypatch.setitem(sys.modules, V.SPEAK_AT, speak)
    monkeypatch.setattr(K, "_kame_provider_keys", lambda p: list(KEYS) if p == "google" else [])
    monkeypatch.setattr(K, "_KAME_ROTATION_DISABLED", False)
    monkeypatch.setattr(K, "_kame_primary_identity", lambda: "google:gemini-4-hydrogen")
    monkeypatch.setattr(K, "lane_lists", lambda preset="": {K.LANE_MAIN: [{"identity": "google:gemini-3.8-flash"}, {"identity": "zai:glm-5"}]})
    monkeypatch.setattr(V, "ON", True)
    monkeypatch.setattr(V, "_REST", {})
    monkeypatch.setattr(V, "BESIDE_S", 0.2)
    monkeypatch.setattr(V, "BESIDE_PER_S", 0.0)
    monkeypatch.setattr(V, "SPEAK_BESIDE_S", 0.2)

    def script(answer):
        def post(model, key, body):
            asked.append((model, key, body))
            return answer(model, key, len(asked), body)
        monkeypatch.setattr(V, "_post", post)
        assert V.bind(K) == [V.LISTEN_AT, V.SPEAK_AT]
        return types.SimpleNamespace(asked=asked, listen=listen, speak=speak)
    return script


def hear(g):
    return asyncio.run(g.listen.transcribe(WEBM))


def test_the_microphone_goes_to_the_quick_model_in_the_users_language(google):
    g = google(lambda *a: HEARD)
    assert hear(g)["text"] == "Bom dia"
    (model, _key, body), = g.asked
    assert model == V.LISTEN_MODEL
    text, sound = body["contents"][0]["parts"]
    assert "probably pt" in text["text"] and sound["inlineData"]["mimeType"] == "audio/webm"


def test_agent_zeros_default_english_is_not_a_hint(google):
    g = google(lambda *a: HEARD)
    g.listen.get_config = lambda: {"language": "en"}
    hear(g)
    assert "probably" not in g.asked[0][2]["contents"][0]["parts"][0]["text"]


def test_an_overloaded_model_is_followed_by_the_users_own_list(google):
    def answer(model, key, n, body):
        if n < 3:
            raise refusal(503)
        return HEARD
    g = google(answer)
    assert hear(g)["text"] == "Bom dia"
    assert [a[0] for a in g.asked] == [V.LISTEN_MODEL, "gemini-4-hydrogen", "gemini-3.8-flash"]


def test_a_spent_key_is_followed_by_the_next_key_of_the_same_model_and_rests(google):
    def answer(model, key, n, body):
        if n == 1:
            raise refusal(429, "You exceeded your current quota. Please retry in 40s.")
        return HEARD
    g = google(answer)
    hear(g)
    assert g.asked[1][0] == V.LISTEN_MODEL and g.asked[1][1] != g.asked[0][1]
    hear(g)
    assert g.asked[2][1] != g.asked[0][1], "the spent key rests"


def test_a_silent_model_does_not_hold_the_recording(google):
    def answer(model, key, n, body):
        if n == 1:
            time.sleep(1.5)
        return HEARD
    g = google(answer)
    began = time.monotonic()

    async def go():
        return await g.listen.transcribe(WEBM), time.monotonic() - began
    heard, took = asyncio.run(go())
    assert heard["text"] == "Bom dia" and took < 1.0


def test_a_model_that_takes_no_thinking_setting_is_asked_without_it(google):
    def answer(model, key, n, body):
        if "thinkingConfig" in body["generationConfig"]:
            raise refusal(400, "Thinking level MINIMAL is not supported for this model.")
        return HEARD
    g = google(answer)
    assert hear(g)["text"] == "Bom dia" and len(g.asked) == 2 and g.asked[0][1] == g.asked[1][1]


def test_when_no_key_answers_a_whisper_already_loaded_does_and_none_is_loaded(google):
    def answer(*a):
        raise refusal(503)
    g = google(answer)
    with pytest.raises(V.VoiceError) as error:
        hear(g)
    assert not any(k in str(error.value) for k in KEYS) and ("local", "", None) not in g.asked
    g.listen.loaded = "base"
    assert hear(g)["text"] == "local"


def test_speaking_gives_a_wav_the_page_can_play(google):
    g = google(lambda *a: SOUND)
    out = asyncio.run(g.speak.synthesize_sentences(["Bom dia.", " "]))
    with wave.open(io.BytesIO(base64.b64decode(out))) as sound:
        assert sound.getframerate() == 24000 and sound.getnframes() == 2400
    assert g.asked[0][0] == V.SPEAK_MODELS[0] and asyncio.run(g.speak.synthesize_sentences([""])) == ""


def test_speaking_asks_another_key_of_the_quick_model_first(google):
    def answer(model, key, n, body):
        if n == 1:
            time.sleep(0.6)
        return SOUND
    g = google(answer)
    asyncio.run(g.speak.synthesize_sentences(["Oi"]))
    assert [a[0] for a in g.asked] == [V.SPEAK_MODELS[0]] * 2 and g.asked[0][1] != g.asked[1][1]


def test_off_or_without_keys_it_is_agent_zeros_own(google, monkeypatch):
    g = google(lambda *a: HEARD)
    K.set_voice_on_keys(False)
    assert hear(g)["text"] == "local"
    K.set_voice_on_keys(True)
    monkeypatch.setattr(K, "_kame_provider_keys", lambda p: [])
    assert hear(g)["text"] == "local"


def test_it_never_loads_an_engine_agent_zero_has_not_loaded(monkeypatch):
    for name in (V.LISTEN_AT, V.SPEAK_AT):
        monkeypatch.delitem(sys.modules, name, raising=False)
    assert V.bind(K) == [] and V.LISTEN_AT not in sys.modules


def test_the_first_recording_of_the_day_is_already_the_keys(google, monkeypatch, tmp_path):
    """Live, 2026-12-29: Agent Zero loads Whisper's module at the first click; bound after it, that click was Whisper's."""
    google(lambda *a: HEARD)
    home = tmp_path / "plugins" / "_whisper_stt" / "helpers"
    home.mkdir(parents=True)
    (home / "runtime.py").write_text("async def transcribe(a, config=None):\n    return {'text': 'local'}\n"
                                     "def get_config():\n    return {}\n", encoding="utf-8")
    for name in ("plugins", "plugins._whisper_stt", "plugins._whisper_stt.helpers", V.LISTEN_AT, V.SPEAK_AT):
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.syspath_prepend(str(tmp_path))
    before = list(sys.meta_path)
    V.start(K)
    V.start(K)
    try:
        import plugins._whisper_stt.helpers.runtime as runtime
        assert asyncio.run(runtime.transcribe(WEBM))["text"] == "Bom dia"
        V.leave()
        assert asyncio.run(runtime.transcribe(WEBM))["text"] == "local" and sys.meta_path == before
    finally:
        V.leave()
        for name in ("plugins", "plugins._whisper_stt", "plugins._whisper_stt.helpers", V.LISTEN_AT):
            sys.modules.pop(name, None)


def test_a_key_google_repeats_in_its_refusal_is_not_shown(google, monkeypatch):
    long = "AIzaSy" + "B7c9" * 8 + "x"
    monkeypatch.setattr(K, "_kame_provider_keys", lambda p: [long] if p == "google" else [])

    def answer(*a):
        raise refusal(403, f"Permission denied: Consumer 'api_key:{long}' has been suspended.")
    g = google(answer)
    monkeypatch.setattr(K, "_kame_provider_keys", lambda p: [long] if p == "google" else [])
    with pytest.raises(V.VoiceError) as error:
        hear(g)
    assert "suspended" in str(error.value) and long not in str(error.value) and long[8:20] not in str(error.value)
