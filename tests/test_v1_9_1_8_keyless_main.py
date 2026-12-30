"""1.9.1.8 block B: Agent Zero with a main KAME holds no key for (an account, Copilot, a local server) and a list set.

Found 2026-12-27 in the real Agent Zero 2.16: the wrapper handed the call back when it saw no key, so the list was never
asked and the task died at the plan's limit (16 s) or with the local server off (57 s). Now the call is KAME's: the main is
asked with Agent Zero's own credentials, and the list answers when it refuses or breaks. With no list: as before.
"""
import asyncio
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import test_v1_8_1_1_reliability  # noqa: E402,F401  (its fake Agent Zero)
import pytest  # noqa: E402
import kame_engine as K  # noqa: E402

LIST = "gemini/gemini-3.8-flash"


def _go(monkeypatch, provider, why, models=LIST, chat=True, helper="", pinned=""):
    K.set_model_switch("auto")
    K.set_fallback_models(models)
    monkeypatch.setattr(K, "_KAME_UTILITY_FALLBACK_MODELS", list(K._KAME_FALLBACK_MODELS) if helper else [])
    monkeypatch.setattr(K, "_kame_pinned", lambda ident: bool(pinned))
    entered, handed_back = [], []

    async def original(self, **kw):
        handed_back.append(1)
        raise ConnectionError(why)

    async def carousel(self, ctx):
        entered.append((ctx["identity"], ctx["all_keys"]))
        return ("ok", "")

    async def answer(*_a):
        return None

    monkeypatch.setattr(K, "_kame_carousel", carousel)
    monkeypatch.setattr(K, "_get_all_api_keys", lambda _model: [])
    door = K._kame_make_entry_wrapper("unified_call", original)
    me = types.SimpleNamespace(a0_model_conf=types.SimpleNamespace(provider=provider, name="m", api_base=""), model_name="openai/m")

    async def call_chat_model():                 # the name Agent Zero calls the conversation's model from
        return await door(me, messages=[], response_callback=answer)

    async def call_utility_model():
        return await door(me, messages=[], response_callback=answer)
    try:
        said = asyncio.run(call_chat_model() if chat else call_utility_model())
    except ConnectionError:
        said = "raised to Agent Zero"
    return entered, handed_back, said


@pytest.mark.parametrize("provider,why", [
    ("codex_oauth", "You have hit your usage limit. Try again in 3 days."),
    ("github_copilot_oauth", "You have hit your usage limit. Try again in 3 days."),
    ("ollama", "connection refused"), ("lm_studio", "connection refused")])
def test_a_main_with_no_key_and_a_list_is_kames_call(monkeypatch, provider, why):
    entered, handed_back, said = _go(monkeypatch, provider, why)
    assert entered == [(f"{provider}:openai/m", [K._KAME_OWN_KEY])] and not handed_back and said == ("ok", "")


@pytest.mark.parametrize("how", [{"models": ""}, {"pinned": "yes"}, {"chat": False}])
def test_no_list_no_fallback_or_a_helper_without_its_own_list_is_handed_back_untouched(monkeypatch, how):
    entered, handed_back, said = _go(monkeypatch, "codex_oauth", "You have hit your usage limit.", **how)
    assert not entered and handed_back and said == "raised to Agent Zero"


def test_a_helper_on_an_account_uses_its_own_list(monkeypatch):
    entered, handed_back, _said = _go(monkeypatch, "codex_oauth", "limit", chat=False, helper="yes")
    assert entered and not handed_back


def _entry(identity, key, fp):
    return types.SimpleNamespace(identity=identity, domain=identity[:3], keys=[key], fp={key: fp}, key_of={fp: key})


def _turns(main):
    return [(c.patient, c.turn) for c in K._kame_walk_candidates([main, _entry("gemini:g", "k1", "fp1")], None, False, False)]


def test_an_account_is_patient_and_the_list_is_the_next_turn():
    assert _turns(_entry("codex_oauth:m", K._KAME_OWN_KEY, "own")) == [(True, 0), (False, 1)]


def test_a_local_server_with_a_made_up_key_is_patient_too(monkeypatch):
    monkeypatch.setattr(K, "_KAME_LOCAL_SEEN", {"other:m"})
    assert _turns(_entry("other:m", "sk-local", "fp0")) == [(True, 0), (False, 1)]


def test_a_main_with_keys_is_not_patient_and_nothing_is_in_a_later_turn():
    assert _turns(_entry("gemini:a", "k0", "fp0")) == [(False, 0), (False, 0)]


def test_a_local_server_that_is_off_rests_as_an_overloaded_model_and_a_cloud_model_does_not(monkeypatch):
    monkeypatch.setattr(K, "_KAME_LOCAL_SEEN", {"other:m"})
    refused = ConnectionError("connection refused")
    kinds = {who: K._kame_kind(refused, who)[0] for who in ("ollama:m", "lm_studio:m", "other:m", "codex_oauth:m", "gemini:m")}
    busy, dead = K._KD.MODEL_BUSY, K._KD.DEAD_CONNECTION
    assert kinds == {"ollama:m": busy, "lm_studio:m": busy, "other:m": busy, "codex_oauth:m": dead, "gemini:m": dead}


@pytest.mark.parametrize("words,least,most", [
    ('"resets_in_seconds": 259200', 86400, 86400), ('"resets_in_seconds": 7200', 7200, 7200),
    (f'"resets_at": {int(time.time()) + 5400}', 5300, 5401)])
def test_the_wait_an_account_states_inside_litellms_text_is_read(words, least, most):
    exc = Exception('litellm.RateLimitError: OpenAIException - {"error": {"type": "usage_limit_reached", "message": "The usage '
                    'limit has been reached", ' + words + '}}')
    value, source = K._extract_retry_delay(exc, with_source=True)
    assert source != "default" and least <= value <= most, (value, source)


def test_a_local_server_that_is_off_is_known_in_seconds_and_one_that_is_on_is_not_held(monkeypatch):
    monkeypatch.setattr(K, "_KAME_LOCAL_SEEN", {"ollama:m"})
    monkeypatch.setattr("urllib.request.getproxies", dict)

    async def go():
        srv = await asyncio.start_server(lambda r, w: w.close(), "127.0.0.1", 0)
        port = srv.sockets[0].getsockname()[1]
        me = types.SimpleNamespace(a0_model_conf=types.SimpleNamespace(provider="ollama", api_base=""),
                                   kwargs={"api_base": f"http://127.0.0.1:{port}"})
        await K._kame_knock(me, "ollama:m")                       # on: nothing raised
        srv.close()
        await srv.wait_closed()
        await K._kame_knock(me, "gemini:m")                       # not the user's machine: never knocked on
        with pytest.raises(ConnectionError):
            await K._kame_knock(me, "ollama:m")
    began = time.monotonic()
    asyncio.run(go())
    assert time.monotonic() - began < K._KAME_KNOCK_S + 1.5
