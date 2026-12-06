"""1.9.0.7 A3: the decision core walks Agent Zero's calls (plan 2.2 A3, the H5 shapes on Agent Zero's fakes).

Every call's selection and failure handling is ``kame_decide.next_action``; each send is ONE request (the call's own
model through ``ctx["attempt"]``, a list model through its class's own entry point); every send is in the ledger,
every refusal goes through ``_kame_kind``, every win through ``note_win``. A virtual clock (kame_vclock.py). No Agent
Zero installation, no network.
"""
from __future__ import annotations

import asyncio
import json
import sys
import threading
import time
import types

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, Refusal, clean, make_ctx  # noqa: F401
from kame_vclock import vt  # noqa: F401
import kame_decide as D
import kame_engine as K

HOME = "google:gemini-3.6-flash"
NEXT, NEXT_ID = "google/gemini-3.5-flash", "google:gemini-3.5-flash"
THIRD, THIRD_ID = "google/gemini-3.7-flash", "google:gemini-3.7-flash"
OTHER, OTHER_ID = "openai/gpt-calm", "openai:gpt-calm"
IDENT = ("The query-per-second (QPS) limit for identical or near-identical request payloads has been exceeded. "
         "See https://ai.dev/rate-limit to manage your rate limits.")


def busy():
    return Refusal("Error code: 503", 503, {"error": {"code": 503, "status": "UNAVAILABLE",
                                                      "message": "This model is currently experiencing high demand."}})


def daily(model):
    return Refusal("Error code: 429 RESOURCE_EXHAUSTED", 429, json.dumps({"error": {
        "code": 429, "status": "RESOURCE_EXHAUSTED", "message": "You exceeded your current quota",
        "details": [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
            "quotaDimensions": {"model": model}, "quotaValue": "20"}]}]}}))


def identical():
    return Refusal(f"Error code: 429 - {IDENT}", 429, json.dumps({"error": {"code": 429, "message": IDENT}}))


class World:
    """Each model answers by a plan: ``plan[who](key, n)`` -> ("answer", delay) | ("silent", s) | (factory, delay)."""

    def __init__(self, vt):
        self.vt = vt
        self.plan = {}
        self.log = []          # dicts: t, who, key, outcome, end, cut

    async def serve(self, who, key, ctx):
        rec = {"t": self.vt.elapsed(), "who": who, "key": key, "outcome": "open", "end": None, "cut": None}
        self.log.append(rec)
        n = sum(1 for r in self.log if r["who"] == who)
        what, delay = self.plan.get(who, lambda k, n: ("answer", 0.5))(key, n)
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            rec.update(outcome="cut", cut=self.vt.elapsed(), end=self.vt.elapsed())
            raise
        if what != "answer":
            rec.update(outcome="refused", end=self.vt.elapsed())
            raise what()
        callback = ctx.get("response_callback")
        try:
            if callback is not None:
                await callback(f"words of {who}", f"words of {who}")
        except asyncio.CancelledError:
            rec.update(outcome="cut", cut=self.vt.elapsed(), end=self.vt.elapsed())
            raise
        rec.update(outcome="answered", end=self.vt.elapsed())
        return (f"answer from {who}", "")

    async def home(self, owner, key, ctx):
        return await self.serve("home", key, ctx)

    def asked(self, who=None):
        return [r for r in self.log if who is None or r["who"] == who]


class Model:
    def __init__(self, provider, name, world):
        self.a0_model_conf = types.SimpleNamespace(provider=provider, api_base="")
        self.model_name = name if "/" not in name else name
        self.world = world
        self.label = f"{provider}/{name}"

    async def unified_call(self, **kwargs):
        return await self.world.serve(self.label, kwargs.get("api_key"), kwargs)


@pytest.fixture
def world(vt, monkeypatch, tmp_path):
    monkeypatch.setenv("KAME_DATA_DIR", str(tmp_path))
    w = World(vt)
    mod = types.ModuleType("models")

    class ModelType:
        CHAT = "Chat"

    class ModelConfig:
        def __init__(self, **kw):
            self.__dict__.update(kw)

        def build_kwargs(self):
            return {}

    mod.ModelType, mod.ModelConfig = ModelType, ModelConfig
    mod.get_chat_model = lambda provider, name, model_config=None, **kw: Model(provider, name, w)
    monkeypatch.setitem(sys.modules, "models", mod)
    monkeypatch.setattr(K, "_kame_provider_keys", lambda provider: list(KEYS) if provider == "google"
                        else ["sk-calm-" + "o" * 20] if provider == "openai" else [])
    K._KAME_FALLBACK_MODEL_CACHE.clear()
    K._KJ.ledger_forget()
    K.set_thought_quiet(0)
    yield w
    K.set_fallback_models("")
    K.set_thought_quiet(None)
    K._KJ.ledger_forget()


def reply(world, identity=HOME, limit=3600.0, messages=("hello",)):
    ctx, lines = make_ctx(world.home)
    ctx["identity"] = identity
    ctx["messages"] = list(messages)
    K._get_identity_state(identity, KEYS)
    try:
        result = world.vt.run(K._kame_carousel(None, ctx), limit=limit)
    except BaseException as exc:            # noqa: BLE001 - the point is what comes out
        result = exc
    return result, ctx, lines


def test_the_first_request_leaves_at_once(world):
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"
    assert world.asked()[0]["t"] <= 0.05


def test_a_503_moves_the_model_with_no_second_key_of_it(world):
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    world.plan["home"] = lambda key, n: (busy, 0.3)
    result, ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}"
    assert len(world.asked("home")) == 1, "no other key of a model that said 503 (model_busy)"
    nxt = world.asked(NEXT)[0]
    assert nxt["t"] <= D.MIN_COPY_GAP_S + 0.05, "the next model is asked at once, after the copy gap at most"


def test_a_daily_429_moves_to_the_next_key_at_once_and_the_bucket_stays_spent(world):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (lambda: daily("gemini-3.6-flash"), 0.2) if key == KEYS[0] else ("answer", 0.5)
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"
    first, second = world.asked("home")[:2]
    assert first["key"] == KEYS[0] and second["key"] != KEYS[0]
    assert second["t"] - first["end"] <= 0.05, "a key refusal moves the key at once"
    ledger = K._kame_ledger_get()
    fp0 = K._kame_key_fp(KEYS[0])
    assert ledger.spent(fp0, ledger.bucket_of(HOME)), "the key's day on the model that refused it"
    # the next reply: 3.6 is busy now and the reply goes to 3.5. Whether the spent key may serve 3.5 is the ledger's
    # word on 3.5's OWN bucket; the port infers nothing from 3.6's refusal (a key and model rest only on their own refusal)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    world.log.clear()
    result, ctx, _ = reply(world, messages=("hello again",))
    assert result[0] == f"answer from {NEXT}"
    if ledger.spent(fp0, ledger.bucket_of(NEXT_ID)):
        assert all(r["key"] != KEYS[0] for r in world.asked(NEXT)), "a spent bucket is skipped"
    kd = ((K._KAME_KEY_HEALTH.get(NEXT_ID) or {}).get("keys") or {}).get(KEYS[0]) or {}
    assert float(kd.get("model_until", 0) or 0) <= K.time.time(), "no 3.5 rest for 3.6's refusal"


def test_an_identical_refusal_holds_google_while_another_provider_answers_at_once(world):
    K.set_fallback_models(f"{NEXT}\n{OTHER}")
    world.plan["home"] = lambda key, n: (identical, 0.4)
    result, ctx, _ = reply(world)
    assert result[0] == f"answer from {OTHER}"
    refused = world.asked("home")[0]
    other = world.asked(OTHER)[0]
    assert other["t"] - refused["end"] <= 0.05, "another lock domain takes the reply at once"
    google = [r for r in world.asked() if r["who"] != OTHER and r is not refused]
    assert all(r["t"] - refused["end"] >= D.LOCK_HOLD_S for r in google), google


def test_a_silent_leader_keeps_its_leg_open_until_the_second_leg_answers(world):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: ("answer", 120.0)
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    result, ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}"
    home, nxt = world.asked("home")[0], world.asked(NEXT)[0]
    assert home["outcome"] == "cut"
    assert home["cut"] >= nxt["end"] - 1e-6, "the silent paid leg is closed only at the win (L7)"


@pytest.mark.parametrize("kwargs", [{"a0_api_mode": "responses", "previous_response_id": "resp_1"},
                                    {"a0_responses_function_tools": [{"type": "function", "name": "t"}]}],
                         ids=["responses state", "native tools"])
def test_on_the_responses_transport_no_other_model_races_the_reply_and_the_walk_still_moves_after(world, kwargs):
    """1.8.2.9 G1, kept: a Gemini function-call turn needs its own signature, so no list model is asked BESIDE the
    reply; a refused lead still walks to the next model, one after the other."""
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: ("answer", 40.0)
    world.plan[NEXT] = lambda key, n: ("answer", 0.5)
    ctx, _lines = make_ctx(world.home)
    ctx["identity"], ctx["messages"], ctx["kwargs"] = HOME, ["hello"], dict(kwargs)
    K._get_identity_state(HOME, KEYS)
    result = world.vt.run(K._kame_carousel(None, ctx), limit=600.0)
    assert result[0] == "answer from home"
    assert not world.asked(NEXT), "nothing raced beside the reply"
    world.log.clear()
    world.plan["home"] = lambda key, n: (busy, 0.2)
    ctx, _lines = make_ctx(world.home)
    ctx["identity"], ctx["messages"], ctx["kwargs"] = HOME, ["another question"], dict(kwargs)
    result = world.vt.run(K._kame_carousel(None, ctx), limit=600.0)
    assert result[0] == f"answer from {NEXT}", "the sequential walk is unchanged"
    assert world.asked(NEXT)[0]["t"] >= world.asked("home")[0]["end"] - 1e-6


def test_on_chat_completions_the_next_model_races_a_silent_reply(world):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: ("answer", 40.0)
    world.plan[NEXT] = lambda key, n: ("answer", 0.5)
    result, ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}"
    assert world.asked(NEXT)[0]["t"] < 20.0


@pytest.fixture
def settings_back():
    yield
    K.set_hedge_mode("adaptive")
    K.set_hedge_max_legs(3)
    K.set_model_switch("auto")
    K.set_no_model_fallback(False)


def test_speed_boost_off_opens_no_leg_beside_the_reply(world, settings_back):
    """1.8.2.7 / 1.8.2.8 ("Saver" races nothing), kept over the core: ``hedge_mode: off``."""
    K.set_fallback_models(NEXT)
    K.set_hedge_mode("off")
    world.plan["home"] = lambda key, n: ("answer", 40.0)
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"
    assert [r["who"] for r in world.asked()] == ["home"]


@pytest.mark.parametrize("cap", [3, 2])
def test_hedge_max_legs_caps_the_open_legs(world, settings_back, cap):
    """The third leg (NEXT, after OTHER on another domain) joins under the default cap of 3, never under 2. Twenty
    quick replies first, so the leg share (L6: 10% of the last lead calls) has room for two legs."""
    K.set_fallback_models(f"{NEXT}\n{OTHER}")
    K.set_hedge_max_legs(cap)
    for n in range(20):
        world.plan["home"] = lambda key, n: ("answer", 0.5)
        reply(world, messages=(f"warm-up {n}",))
    world.log.clear()
    world.plan["home"] = lambda key, n: ("answer", 90.0)
    world.plan[OTHER] = lambda key, n: ("answer", 85.0)
    world.plan[NEXT] = lambda key, n: ("answer", 0.5)
    result, ctx, _ = reply(world)
    opened = sorted([(r["t"], 1) for r in world.asked()] + [((r["end"] or 1e9), -1) for r in world.asked()])
    most = run = 0
    for _t, step in opened:
        run += step
        most = max(most, run)
    if cap == 3:
        assert result[0] == f"answer from {NEXT}" and most == 3, world.log
    else:
        assert not world.asked(NEXT) and most == 2, world.log


@pytest.mark.parametrize("how", ["never", "ignore flag"])
def test_never_switch_and_the_ignore_flag_keep_every_request_on_the_model(world, settings_back, how):
    """1.8.3.1, kept: with ``model_switch: never`` (or the per-chat ignore flag) no list model is asked, not even
    when the model is busy; the model is asked again on the core's retry schedule and answers when it is back."""
    K.set_fallback_models(f"{NEXT}\n{OTHER}")
    if how == "never":
        K.set_model_switch("never")
    else:
        K.set_no_model_fallback(True)
    world.plan["home"] = lambda key, n: (busy, 0.2) if n == 1 else ("answer", 0.5)
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"
    assert {r["who"] for r in world.asked()} == {"home"}


def test_legs_go_only_to_models_that_are_ok(world):
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    world.plan["home"] = lambda key, n: (busy, 0.2)
    world.plan[NEXT] = lambda key, n: (busy, 0.2)
    reply(world)                                   # home and NEXT said 503: both are busy in the ledger now
    world.log.clear()
    world.plan["home"] = lambda key, n: ("answer", 120.0)
    world.plan[NEXT] = lambda key, n: ("answer", 0.5)
    world.plan[THIRD] = lambda key, n: ("answer", 1.0)
    result, ctx, _ = reply(world, messages=("another question",))
    assert NEXT not in [r["who"] for r in world.asked()], "a busy model is asked only as a probe or a retry"


def test_every_request_is_noted_in_the_ledger(world):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)
    ledger = K._kame_ledger_get()
    assert ledger is not None
    buckets = {ledger.bucket_of(HOME), ledger.bucket_of(NEXT_ID)}      # whatever the ledger says they are
    sent = sum(ledger.count(K._kame_key_fp(k), b) for k in KEYS for b in buckets)
    assert sent == len(world.asked()), "every request, of the home model and of its leg, counted on its bucket"
    assert ledger.model_state(HOME)["state"] == "busy"


def test_a_main_beaten_clearly_is_slow_and_the_faster_model_leads_the_next_reply(world):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: ("answer", 60.0)
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    reply(world)
    ledger = K._kame_ledger_get()
    state = ledger.slow_state(HOME)
    assert state is not None and state[0] and state[1] == NEXT_ID, "note_win judged R1a at the win"
    world.log.clear()
    result, ctx, _ = reply(world, messages=("next question",))
    assert world.asked()[0]["who"] == NEXT, "the faster model leads while the main's window runs"


def test_the_ledger_is_written_off_the_request_thread_and_read_back(world, tmp_path, monkeypatch):
    monkeypatch.setattr(K._KJ, "SHARE_HEALTH_ON", True)
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)
    threads = []
    real_flush = K._KJ._ledger_flush

    def flush():
        real_flush()                         # written first: the test reads the file once the thread is noted
        threads.append(threading.current_thread())
    K._KJ._LEDGER["timer"] = None
    K._KJ._LEDGER["last"] = 0.0              # no flush just before (an earlier test's): the timer fires at once
    original = K._KJ._ledger_flush
    K._KJ._ledger_flush = flush
    try:
        K._KJ.ledger_touch()
        deadline = time.perf_counter()
        for _ in range(300):
            if threads:
                break
            threading.Event().wait(0.02)
    finally:
        K._KJ._ledger_flush = original
    assert threads and threads[0] is not threading.main_thread()
    path = tmp_path / "ledger.json"
    assert path.is_file()
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["schema"] == D.SCHEMA
    assert all(KEYS[0] not in json.dumps(doc) for _ in [0]), "no key in the file"
    K._KJ.ledger_forget()
    again = K._kame_ledger_get()
    assert again.model_state(HOME)["state"] == "busy", "the busy state came back from the file"


def test_share_pool_health_off_keeps_the_ledger_in_memory_only(world, tmp_path, monkeypatch):
    monkeypatch.setattr(K._KJ, "SHARE_HEALTH_ON", False)
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)
    K._KJ._ledger_flush()
    assert not (tmp_path / "ledger.json").exists()
    assert K._kame_ledger_get().model_state(HOME)["state"] == "busy", "the process still remembers"


def test_a_corrupt_ledger_file_reads_as_an_empty_ledger(world, tmp_path, monkeypatch):
    monkeypatch.setattr(K._KJ, "SHARE_HEALTH_ON", True)
    (tmp_path / "ledger.json").write_text("{ nope", encoding="utf-8")
    K._KJ.ledger_forget()
    ledger = K._kame_ledger_get()
    assert ledger is not None and ledger.model_state(HOME)["state"] == "ok"
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"


@pytest.mark.parametrize("exc, kind", [
    (daily("gemini-3.6-flash"), D.DAY_SPENT),
    (busy(), D.MODEL_BUSY),
    (identical(), D.IDENTICAL_LOCK),
    (Refusal("Error code: 429", 429, json.dumps({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
            {"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "20s"}]}})), D.MINUTE_SPENT),
    (ConnectionError("Connection reset by peer"), D.DEAD_CONNECTION),
    (Refusal("Error code: 400 - Request contains an invalid argument.", 400,
             json.dumps({"error": {"code": 400, "status": "INVALID_ARGUMENT"}})), D.REQUEST_FAULT),
    (Refusal("Error code: 413 request too large", 413, json.dumps({"error": {"code": 413}})), D.TOO_BIG),
    (Refusal("Error code: 401 API key not valid", 401,
             json.dumps({"error": {"code": 401, "message": "API key not valid. Please pass a valid API key."}})),
     D.CREDENTIAL),
])
def test_kinds_of_the_owners_refusals(exc, kind):
    got, _retry, _named = K._kame_kind(exc, "google:gemini-3.6-flash")
    assert got == kind


def test_a_daily_429_names_its_bucket():
    """The adapter reads the model the provider's body names (H1); what that means for buckets is the core's."""
    kind, _retry, named = K._kame_kind(daily("gemini-3.6-flash"), "google:gemini-3.6-flash")
    assert kind == D.DAY_SPENT and named == "gemini-3.6-flash"
