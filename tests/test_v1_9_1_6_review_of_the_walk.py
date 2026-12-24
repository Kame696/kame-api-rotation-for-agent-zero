"""1.9.1.6 in Agent Zero: what the review of 2026-12-23 found in the walk and beside it (A1 to A7, F1;
``hermes/research/1.9.1.6/REVIEW.md``). Hermes' twins: test_1_9_1_6_review_of_the_walk, test_1_9_1_6_a_call_being_written.

A reply that waits for ever with nothing asked is the worst thing KAME can do: the user stops it by hand. Virtual clock, no network.
"""
from __future__ import annotations

import asyncio
import time

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, Refusal, clean, make_ctx  # noqa: F401  (fixtures are used by name)
from test_v1_9_0_6_never_stop import flight, overloaded, prov  # noqa: F401
from test_v1_9_0_7_decide_wiring import NEXT, OTHER
from test_v1_9_1_5_walk_fan import LATE, events, free, plain_world, timetable, vt, world  # noqa: F401
from test_v1_9_1_5_walk_hold import WHOLE, begins, took
import kame_awareness as W
import kame_decide as D
import kame_engine as K
import kame_quirks as Q

MALFORMED = "Model generated a malformed response that could not be parsed. Please retry the request."


def said(http, message, **more):
    return lambda: Refusal(f"Error code: {http} - {message}", http, {"error": {"code": http, "message": message, **more}})


FAULT = said(400, "invalid argument", status="INVALID_ARGUMENT")
BROKEN = said(400, MALFORMED)
TOO_LONG = said(400, "This model's maximum context length is 8192 tokens", status="context_length_exceeded")
BAD_KEY = said(401, "Incorrect API key provided")
EMPTY, OK = "empty", "ok"


def chain(vt, prov, plan, keys=1, limit=900.0):
    """One reply: ``home`` is the main model (``keys`` keys), ``gpt`` the list's only entry, on Agent Zero's own key. Each
    says the steps of its plan, the last one again and again. Returns (answer or error, what was asked)."""
    K.set_fallback_models("openai/gpt-5.1" if "gpt" in plan else "")
    count, asked = {}, []

    async def serve(who, _ctx):
        name = next(x for x in plan if x in who)
        n = count[name] = count.get(name, 0) + 1
        asked.append(name)
        assert len(asked) < 200, "asked without a pause"
        await asyncio.sleep(0.5)
        step = plan[name][min(n, len(plan[name])) - 1]
        if callable(step):
            raise step()
        return ("" if step == EMPTY else "hi", "")
    prov.serve = serve
    ctx, _lines = make_ctx(prov.home, keys=KEYS[:keys])
    ctx["flight"] = flight()
    try:
        return vt.run(K._kame_carousel(None, ctx), limit=limit), asked
    except Refusal as exc:
        return exc, asked


# --------------------------------------------------------------------- A1: never a wait with nothing to ask
@pytest.mark.parametrize("plan", [
    {"home": [FAULT], "gpt": [EMPTY, OK]},
    {"home": [BROKEN], "gpt": [EMPTY, OK]},
    {"home": [TOO_LONG], "gpt": [EMPTY, OK]},
    {"home": [EMPTY, OK], "gpt": [FAULT]},
], ids=["refused then empty", "broken twice then empty", "too long then empty", "empty then refused"])
def test_an_empty_answer_beside_a_refused_request_is_asked_again(vt, prov, plan):
    got, asked = chain(vt, prov, plan)
    assert not isinstance(got, BaseException) and got[0] == "hi", (got, asked)
    assert vt.elapsed() < 60.0, vt.elapsed()


@pytest.mark.parametrize("plan, keys", [
    ({"home": [FAULT], "gpt": [BAD_KEY]}, 3),
    ({"home": [TOO_LONG], "gpt": [BAD_KEY]}, 1),
    ({"home": [BAD_KEY], "gpt": [FAULT]}, 1),
])
def test_a_refused_request_and_a_bad_key_end_the_reply(vt, prov, plan, keys):
    got, asked = chain(vt, prov, plan, keys=keys)
    assert isinstance(got, Refusal), (got, asked)
    assert asked.count("gpt") == 1, f"Agent Zero's own key is the only one KAME knows for it: {asked}"


def test_a_bad_key_of_the_list_leaves_a_busy_main_the_reply(vt, prov):
    got, asked = chain(vt, prov, {"home": [overloaded, overloaded, OK], "gpt": [BAD_KEY]})
    assert not isinstance(got, BaseException) and got[0] == "hi" and asked.count("gpt") == 1, (got, asked)


# --------------------------------------------------------------------------- A2: a denial with no status
@pytest.mark.parametrize("status", [None, 403])
def test_every_key_denied_ends_the_reply_whatever_the_status(vt, prov, status):
    words = ("litellm.APIConnectionError: BedrockException - An error occurred (AccessDeniedException) when calling the "
             "InvokeModel operation: User is not authorized to perform: bedrock:InvokeModel")
    got, asked = chain(vt, prov, {"home": [lambda: Refusal(words, status, {"message": words})]}, keys=3)
    assert isinstance(got, Refusal) and len(asked) == 3, (got, asked)
    assert vt.elapsed() < 30.0


DENIED, NAMED = said(403, "Forbidden"), said(403, "This key may not use model gemini-3.8-flash")


@pytest.mark.parametrize("plan, keys", [
    ({"home": [BAD_KEY, DENIED]}, 3), ({"home": [DENIED, DENIED, NAMED]}, 3),
    ({"home": [BAD_KEY], "gpt": [DENIED]}, 1), ({"home": [DENIED], "gpt": [BAD_KEY]}, 1), ({"home": [BAD_KEY], "gpt": [BAD_KEY]}, 3),
], ids=["a bad key and denied ones", "bare and by name", "bad and denied", "denied and Agent Zero's own bad", "all bad"])
def test_keys_closed_in_different_ways_end_the_reply_too(vt, prov, plan, keys):
    got, asked = chain(vt, prov, plan, keys=keys)
    assert isinstance(got, Refusal) and len(asked) == keys + ("gpt" in plan), (got, asked)


def test_agent_zeros_own_key_denied_at_one_provider_is_not_denied_at_the_next(vt, prov):
    K.set_fallback_models("openai/gpt-5.1\nanthropic/claude-sonnet-5")
    asked = []

    async def serve(who, _ctx):
        asked.append(who)
        await asyncio.sleep(0.5)
        if "claude" in who:
            return ("hi", "")
        raise (DENIED if "gpt" in who else FAULT)()
    prov.serve = serve
    ctx, _lines = make_ctx(prov.home, keys=KEYS[:1])
    ctx["flight"] = flight()
    assert vt.run(K._kame_carousel(None, ctx), limit=900.0)[0] == "hi", asked


# ----------------- F7 and F4 were Hermes' alone: here what is one model's already left the key to the others
ALLOWANCE = said(403, "The free tier of the model has been exhausted.", status="FREE_TIER_ONLY_EXHAUSTED")


@pytest.mark.parametrize("refusal, stays", [(ALLOWANCE, True), (NAMED, True), (said(402, "Insufficient account balance"), False),
                                            (DENIED, True), (BAD_KEY, False)],
                         ids=["one model's allowance", "denied by name", "no money", "denied bare", "a bad key"])
def test_the_key_goes_on_with_the_replys_next_model(plain_world, monkeypatch, refusal, stays):
    """The list's first model is on the same key, its second on another provider's: which one is asked next says it. (A bare
    denial asks the next model once, since 1.8.2.7: a plan's answer about one model.)"""
    monkeypatch.setattr(K, "_kame_provider_keys", lambda p: KEYS[:1] if p == "google" else ["sk-calm-" + "o" * 20])
    K.set_fallback_models(f"{NEXT}\n{OTHER}")
    plain_world.plan["home"] = lambda key, n: (refusal, 0.3)
    ctx, _lines = make_ctx(plain_world.home, keys=KEYS[:1])
    assert plain_world.vt.run(K._kame_carousel(None, ctx), limit=900.0)[0].startswith("answer from")
    assert [r["who"] for r in plain_world.log] == ["home", NEXT if stays else OTHER]


# --------------------------------------------------------------- A3: a call with only some of its marks gone
@pytest.mark.parametrize("call", [
    "call:code_execution_tool{code:<ctrl46>ls -la<ctrl46>,runtime:terminal,session:0}",
    'call:code_execution_tool{code:"ls -la",runtime:terminal,session:0}',
    "call:code_execution_tool{code:cd /a0\\nls -la,runtime:terminal,session:0}",
    "call:code_execution_tool{code:rm -rf build,foo:1 2,runtime:terminal,session:0}",
    "call:code_execution_tool{code:ls}\ncall:code_execution_tool{code:pwd}",
])
def test_a_command_that_may_be_read_wrong_is_not_read(call):
    told = '{"tool_name": "code_execution_tool", "tool_args": {"runtime": "terminal", "session": 0, "code": "ls"}}'
    assert Q.lost_call("Malformed function call: " + call, lambda: told) is None


def test_a_call_with_no_marks_at_all_is_still_read():
    told = '{"tool_name": "code_execution_tool", "tool_args": {"runtime": "terminal", "session": 0, "code": "ls"}}'
    call = "Malformed function call: call:code_execution_tool{code:ls -la | head -5,runtime:terminal,session:0}"
    assert Q.lost_call(call, lambda: told)[1] == {"code": "ls -la | head -5", "runtime": "terminal", "session": 0}


# ------------------------------------------------------------- A4: one model's allowance is that model's
@pytest.mark.parametrize("status, words, other_rests", [
    (403, "The free tier of the model has been exhausted. If you wish to continue access the model on a paid basis, please "
          "disable the \"use free tier only\" mode in the management console.", False),
    (429, "Free allocated quota exceeded.", False),
    (402, "Insufficient account balance", True),
])
def test_the_keys_other_models_rest_only_when_the_account_is_empty(clean, status, words, other_rests):  # noqa: F811
    one, other, key = "alibaba:model-a", "alibaba:model-b", KEYS[0]
    with K._KAME_LOCK:
        for identity in (one, other):
            K._get_identity_state(identity, [key])
    K._kame_decide_failure(one, key, said(status, words, code="insufficient_quota")())
    with K._KAME_LOCK:
        rest = {i: K._get_identity_state(i, [key])["keys"][key]["sick_until"] - time.time() for i in (one, other)}
    assert rest[one] > 60.0 and (rest[other] > 60.0) is other_rests, rest


# ---------------------------------------------------------------- A5: an answer asked again is no error shown
def test_a_broken_answer_asked_again_is_not_shown_as_handed_over(vt, prov, monkeypatch):
    kinds = []
    real = K._kame_event
    monkeypatch.setattr(K, "_kame_event", lambda kind, *a, **k: (kinds.append(kind), real(kind, *a, **k))[1])
    got, _asked = chain(vt, prov, {"home": [BROKEN, OK]}, keys=3)
    assert not isinstance(got, BaseException) and got[0] == "hi", got
    assert "surfaced" not in kinds, kinds
    kinds.clear()
    got, _asked = chain(vt, prov, {"home": [BROKEN]}, keys=3)
    assert isinstance(got, Refusal) and "surfaced" in kinds, "broken again: Agent Zero gets it, and the page says so"


# ----------------------------------------------------------- F1: an answer being written that only pauses
def test_an_answer_that_pauses_is_no_dead_connection_however_old_its_request(world, monkeypatch):
    monkeypatch.setattr(D, "_race_leg", timetable())
    monkeypatch.setattr(D, "leg_ceiling_s", lambda *_a: 5.0)
    K.set_fallback_models(NEXT)
    free()
    world.plan[NEXT] = lambda key, n: LATE
    begins(world, "home", 1.0, "goes on", after=20.0)
    answer, wait, _ctx = took(world)
    assert answer == WHOLE and wait < 23.0, (answer, wait)
    assert [r["who"] for r in world.log].count("home") == 1


# ----------------------------------------------------------------------- A6: what the agent is told
def test_a_model_with_no_key_that_answered_is_not_called_unasked():
    listed = W.models([{"identity": "ollama:qwen3:8b"}, {"identity": "openai:gpt-5.1"}], [], 1000.0, lambda a, b: a == b)
    answers = [{"at": 995.0, "model": "ollama:qwen3:8b", "first_s": 1.2, "total_s": 5.0}]
    said_of = W.detail("1.9.1.6", listed, [], answers, 1000.0).splitlines()
    assert "1. qwen3:8b: answers, with no key KAME knows of" in said_of and "2. gpt-5.1: not asked since KAME started" in said_of, said_of


def test_with_the_rotation_off_the_agent_is_told_nothing(monkeypatch):
    monkeypatch.setattr(K, "_kame_agent_views", lambda _id: ([{"name": "m", "free": 1, "keys": 2, "busy": False,
                                                              "before": False}], [], 1000.0))
    assert "1 of 2 keys free" in K.agent_line("c")
    monkeypatch.setattr(K, "_KAME_ROTATION_DISABLED", True)
    assert K.agent_line("c") == ""


# ------------------------------------------------------------------ A7: a long word costs no time
@pytest.mark.parametrize("tail", ["7" * 60000, "a1" * 30000, "x" * 60000], ids=["digits", "both", "letters"])
def test_a_refusal_with_a_very_long_word_is_read_at_once(tail):
    started = time.perf_counter()
    Q.quota_reach("rate_limit", "", "Rate limit exceeded for " + tail, {"error": {"message": "limit for " + tail}})
    Q.names_one_model("not allowed for " + tail)
    assert time.perf_counter() - started < 0.5
