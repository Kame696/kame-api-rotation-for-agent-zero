"""1.9.1.5 in Agent Zero: the fan through the real walk (the core's own rules: test_v1_9_1_5_fan.py; the same shapes in
Hermes: ``hermes/tests/test_1_9_1_5_walk_fan.py``).

The owner's shape: one main, fourteen free Google keys, a list behind it. The reply's own request and its copies are one
model on several keys: request 1 of ``home`` is the reply's, 2 and 3 its copies, 4 and 5 the later ones. A virtual clock
(kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import asyncio
import json

import pytest

from test_v1_8_2_7_speed_fallback import Refusal, clean, make_ctx  # noqa: F401
from test_v1_9_0_7_calls_every_leg import rows_on, warm  # noqa: F401
from test_v1_9_0_7_decide_wiring import HOME, NEXT, NEXT_ID, THIRD, busy, vt, world as plain_world  # noqa: F401  (fixtures, by name)
import kame_decide as D
import kame_engine as K

KEYS = [f"AIzaSyTEST1915-{c * 10}" for c in "abcdefghijklmn"]
LATE = ("answer", 300.0)


def timetable(copies=(), others=()):
    """The core's race (``D._race_leg``) on a timetable: what the port does with each request is tested here, not when one is
    worth sending (``test_v1_9_1_5_fan``, ``_race``). ``copies``: seconds after the reply's request for each copy of its
    model; ``others``: the same for another model of the list, each once."""
    def leg(cs, pool, ledger, stats, now, schedule, waits):
        if not cs.legs or not cs.fan:
            return None
        first = min(cs.legs, key=lambda x: x.asked_at)
        sent = sum(cs.fans.values()) - cs.raced
        rest = [c for c in pool if c.entry != first.entry and c.entry not in set(cs.fans) | cs.skipped] if cs.cross else []
        plan = [(others[cs.raced], c) for c in rest[:1] if cs.raced < len(others)]
        plan += [(copies[sent], c) for c in pool if c.entry == first.entry and c.entry not in cs.skipped
                 and sent < len(copies)]
        for at, c in sorted(plan, key=lambda x: x[0]):
            free_now = D._free_of(c, ledger, now, cs)[1]
            if free_now and first.asked_at + at <= now:
                return D._send(c, free_now, D.FAN, D.FAN if c.entry == first.entry else D.WHY_TRY, ledger)
            waits.append(first.asked_at + at)
        return None
    return leg


COPIES = (0.0, 0.0, 0.0, 4.0, 4.0, 8.0)
THE_RULE = D._race_leg


@pytest.fixture
def world(plain_world, monkeypatch):
    monkeypatch.setattr(K, "_kame_provider_keys", lambda provider: list(KEYS) if provider == "google" else [])
    monkeypatch.setattr(D, "_race_leg", timetable(COPIES))
    return plain_world


def reply(world, messages=("hello",), limit=3600.0, screen=None, **extra):
    """One reply of the main on the fourteen keys: (what came out, its context, the live lines). ``screen``: a list for
    the whole text Agent Zero is handed at each chunk, which is what it draws."""
    ctx, lines = make_ctx(world.home, keys=KEYS)
    ctx.update(identity=HOME, messages=list(messages), **extra)
    if screen is not None:
        async def draw(_delta, full):
            screen.append(full)
        ctx["response_callback"], ctx["reasoning_callback"], ctx["tokens_callback"] = \
            K._kame_wrap_callbacks(ctx, draw, None, None)
    K._get_identity_state(HOME, KEYS)
    try:
        result = world.vt.run(K._kame_carousel(None, ctx), limit=limit)
    except BaseException as exc:            # noqa: BLE001 - the point is what comes out
        result = exc
    return result, ctx, lines


def day(limit=20, retry="8h32m36.9s"):
    """Google's refusal of a spent free day as LiteLLM hands it over (his refusals.jsonl, 2026-12)."""
    return Refusal("litellm.RateLimitError: litellm.RateLimitError: vertex_ai_betaException - b'" + json.dumps({"error": {
        "code": 429, "status": "RESOURCE_EXHAUSTED", "message":
            "You exceeded your current quota, please check your plan and billing details. * Quota exceeded for metric: "
            f"generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: {limit}, model: "
            "gemini-3.6-flash, description: Generate content requests per day limit exceeded on Free Tier. "
            f"Please retry in {retry}."}}) + "'", 429)


def minute():
    return Refusal("Error code: 429 RESOURCE_EXHAUSTED", 429, json.dumps({"error": {
        "code": 429, "status": "RESOURCE_EXHAUSTED", "message": "You exceeded your current quota", "details": [
            {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
                {"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]},
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "20s"}]}}))


def free(keys=KEYS, entry=HOME, limit=20):
    """Yesterday's refusals called these keys free, in the form a restart reads them."""
    ldg = K._kame_ledger_get()
    at = ldg.wall() - 3600.0
    ldg.from_json({"schema": D.SCHEMA, "free": [[K._kame_key_fp(k), "*", at] for k in keys],
                   "day_limits": {ldg.bucket_of(entry): [limit, at]}})
    return ldg


def script(world, who, **answers):
    """``r1``, ``r2``...: what the first, second... request of ``who`` in this reply gets; ``rest`` for the others."""
    rest = answers.pop("rest", LATE)
    by_n = {int(k[1:]): v for k, v in answers.items()}
    world.plan[who] = lambda key, n: by_n.get(n, rest)


def events():
    return [(e.get("kind"), str(e.get("reason") or "")) for e in K._KJ.EVENTS.recent()]


def noted(monkeypatch):
    out, real = [], K._kame_health_note
    monkeypatch.setattr(K, "_kame_health_note", lambda ident, ok, call_id=None: (out.append((ident, ok)),
                                                                                 real(ident, ok, call_id))[1])
    return out


# ------------------------------------------------------------------------------------------------ the first word
def test_a_silent_request_is_answered_by_its_copy_on_another_free_key(world):
    free()
    script(world, "home", r3=("answer", 3.0))
    t0 = world.vt.elapsed()
    result, ctx, _ = reply(world)
    home = world.asked("home")
    assert result[0] == "answer from home"
    assert world.vt.elapsed() - t0 == pytest.approx(3.0, abs=0.3), "the wait is the quickest copy's, not the request's"
    assert len(home) == 4 and home[3]["t"] - home[0]["t"] < 0.1, "three copies leave with the request"
    assert len({r["key"] for r in home}) == 4, "each on a key of its own"
    assert [r["outcome"] for r in home] == ["cut", "cut", "answered", "cut"]


def test_later_copies_join_a_request_still_silent(world):
    free()
    script(world, "home", r7=("answer", 1.0))
    result, _ctx, _ = reply(world)
    home = world.asked("home")
    assert result[0] == "answer from home"
    assert [round(r["t"] - home[0]["t"]) for r in home] == [0, 0, 0, 0, 4, 4, 8]


def test_the_rule_asks_the_model_expected_to_speak_first(world, rows_on, warm, monkeypatch):
    """The main is usually much slower than another model of the list: that one is asked beside it, and the page names it as
    the one that answered."""
    monkeypatch.setattr(D, "_race_leg", THE_RULE)
    K.set_fallback_models(NEXT)
    ldg = free()
    ldg._day_limits[ldg.bucket_of(NEXT_ID)] = [20.0, ldg.wall() - 3600.0, 0.0]
    warm(HOME, 12.0)
    warm(NEXT_ID, 2.0)
    script(world, "home")
    script(world, NEXT, r1=("answer", 2.0))
    t0 = world.vt.elapsed()
    result, ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}" and world.vt.elapsed() - t0 == pytest.approx(2.0, abs=0.3)
    home, other = world.asked("home"), world.asked(NEXT)
    assert len(home) == 1 and len(other) == 1, (home, other)
    assert len({r["key"] for r in home + other}) == 2, "each on a key of its own"
    assert ctx["facts"]["attempts"] == 1, "this port counts per model, and the reply's row names the one that answered"
    assert [(r["role"], r["entry"]) for r in rows_on() if r["outcome"] == "ok"] == [("fan", NEXT_ID)]
    assert K._KAME_REPLIES[-1]["name"] != K._KAME_REPLIES[-1].get("for_name"), K._KAME_REPLIES[-1]
    assert len([r for _k, r in events() if "asked beside the reply" in r]) == 1, events()


def test_a_key_spent_for_its_day_is_asked_again_and_serves(world, monkeypatch):
    """Every key was refused for its day a minute ago and the pool rests them for the hour. The core asks them again, one at a
    time (``D._spent_again``); the one that answers is an ordinary key again: no hour of silence."""
    monkeypatch.setattr(D, "_race_leg", THE_RULE)
    ldg = free()
    for k in KEYS:
        ldg.refused(D.Refusal(D.DAY_SPENT, HOME, K._kame_key_fp(k), ldg.clock(), free="*", limit=20, retry_after_s=36000.0),
                    "old", "google")
        K._kame_decide_failure(HOME, k, day())
    world.vt.advance(60.0)
    K._KJ.EVENTS.clear() if hasattr(K._KJ.EVENTS, "clear") else None
    before = len(events())
    script(world, "home", r1=(day, 0.4), r2=(day, 0.4), r3=(day, 0.4), r4=("answer", 1.0))
    t0 = world.vt.elapsed()
    result, _ctx, _ = reply(world)
    home = world.asked("home")
    assert result[0] == "answer from home" and world.vt.elapsed() - t0 < 3.5
    assert len({r["key"] for r in home}) == len(home) == 4, "one key at a time, each once"
    assert all(b["t"] >= a["end"] - 0.01 for a, b in zip(home, home[1:])), home
    new = events()[: len(events()) - before] + events()[before:]
    assert len([1 for _k, r in events() if "looked used up" in r]) == 1, new
    assert not [1 for _k, r in events() if r == "took over"], events()
    key = home[-1]["key"]
    assert not ldg.spent(K._kame_key_fp(key), ldg.bucket_of(HOME))
    assert float(K._get_identity_state(HOME, KEYS)["keys"][key].get("sick_until") or 0) == 0.0


def test_keys_never_called_free_get_one_request(world):
    script(world, "home", r1=("answer", 9.0))
    reply(world)
    assert len(world.asked("home")) == 1


@pytest.mark.parametrize("change", [lambda: K.set_hedge_mode("off"), lambda: K.set_hedge_max_legs(1),
                                    lambda: K.set_hedge_max_legs(2)], ids=["off", "one", "two"])
def test_a_user_who_asked_for_fewer_requests_gets_no_copies(world, change):
    free()
    change()
    try:
        script(world, "home", r1=("answer", 3.0))
        reply(world)
        assert len(world.asked("home")) == 1
    finally:
        K.set_hedge_mode("adaptive")
        K.set_hedge_max_legs(3)


def test_a_background_job_gets_no_copies(world):
    free()
    script(world, "home", r1=("answer", 3.0))
    result, _ctx, _ = reply(world, messages=["name this chat"], main_chat=False, aux_task="utility")
    assert result[0] == "answer from home" and len(world.asked("home")) == 1


def test_on_the_responses_transport_only_the_replys_own_model_is_copied(world):
    """1.8.2.9 G1: no other model beside a function-call turn. Its own copies are the same request on other keys."""
    K.set_fallback_models(NEXT)
    free()
    script(world, "home", r3=("answer", 30.0))
    world.plan[NEXT] = lambda key, n: ("answer", 0.5)
    result, _ctx, _ = reply(world, kwargs={"a0_responses_function_tools": [{"type": "function"}]})
    assert result[0] == "answer from home" and not world.asked(NEXT)
    assert len(world.asked("home")) == 7


# ------------------------------------------------------------------------------------------------ refusals
def test_a_copys_503_changes_nothing_while_the_request_is_out(world):
    K.set_fallback_models(NEXT)
    ldg = free()
    script(world, "home", r1=("answer", 1.8), rest=(busy, 0.3))
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"
    assert not world.asked(NEXT), "the next model is not asked for a copy's refusal"
    assert ldg.model_state(HOME)["state"] == "ok"
    assert not [k for k, _r in events() if k in ("switch", "recovery")], events()
    assert ctx["facts"]["attempts"] == 1


def test_a_request_refused_on_its_key_is_carried_on_by_a_copy_already_out(world):
    K.set_fallback_models(NEXT)
    free()
    script(world, "home", r1=(minute, 0.3), r2=("answer", 1.5))
    t0 = world.vt.elapsed()
    result, ctx, _ = reply(world)
    assert result[0] == "answer from home"
    assert world.vt.elapsed() - t0 == pytest.approx(1.5, abs=0.3)
    assert len(world.asked("home")) == 4 and not world.asked(NEXT), "no new request took its place"
    assert ctx["facts"]["attempts"] == 2, "the copy was the reply's second request"


def test_a_503_of_the_request_itself_still_asks_the_next_model_at_once(world):
    K.set_fallback_models(NEXT)
    ldg = free()
    script(world, "home", r1=(busy, 0.3))
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {NEXT}"
    assert world.asked(NEXT)[0]["t"] - world.asked("home")[0]["end"] <= D.MIN_COPY_GAP_S + 0.1, \
        "the copies delay the next model by nothing (RULES R17)"
    assert ldg.model_state(HOME)["state"] == "busy"


def test_an_empty_copy_costs_the_reply_nothing(world, rows_on):
    """Agent Zero asks again after an empty answer, twice at most: a copy that came back empty spends none of it."""
    free()
    real, n = world.serve, {"n": 0}

    async def serve(who, key, ctx):
        n["n"] += 1
        if n["n"] in (2, 3):
            world.log.append({"t": world.vt.elapsed(), "who": who, "key": key, "outcome": "empty", "end": None,
                              "cut": None})
            await asyncio.sleep(0.5)
            return ("", "")
        return await real(who, key, ctx)
    world.serve = serve
    script(world, "home", r1=("answer", 3.0))
    result, _ctx, _ = reply(world)
    assert result[0] == "answer from home" and len(world.asked("home")) == 4
    assert sorted((r["role"], r["outcome"]) for r in rows_on() if r.get("role")) == [
        ("fan", "empty"), ("fan", "empty"), ("fan", "lost"), ("lead", "ok")]


# ------------------------------------------------------------------------------------------------ what it teaches
def test_google_calls_a_key_free_and_the_mark_is_kept(world):
    world.plan["home"] = lambda key, n: (day, 0.2) if n == 1 else ("answer", 0.5)
    reply(world)
    ldg = K._kame_ledger_get()
    told, bucket = world.asked("home")[0]["key"], ldg.bucket_of(HOME)
    assert ldg.is_free(K._kame_key_fp(told), bucket)
    assert ldg.to_json()["day_limits"][bucket][0] == 20
    other = next(k for k in KEYS if k != told)
    assert not ldg.is_free(K._kame_key_fp(other), bucket), "one key's plan says nothing of another's"


def test_the_first_word_of_a_late_copy_is_the_wait_the_reply_had(world, monkeypatch, rows_on):
    free()
    taught = []
    monkeypatch.setattr(K, "_kame_remember_first_word", lambda ctx, ident, r, s: taught.append((ident, s)))
    script(world, "home", r5=("answer", 1.0))
    reply(world)
    assert taught == [(HOME, pytest.approx(5.0, abs=0.2))], "1 s from its own start, 5 s from the request it copies"
    won = [r for r in rows_on() if r["outcome"] == "ok"]
    assert [r["role"] for r in won] == ["fan"]


def test_the_requests_that_lost_to_a_copy_are_no_sign_against_the_model(world, monkeypatch):
    free()
    out = noted(monkeypatch)
    monkeypatch.setattr(D, "trigger_s", lambda *a, **k: 0.2)         # every loser is "past its usual time"
    monkeypatch.setattr(D, "late_s", lambda *a, **k: 60.0)
    script(world, "home", r3=("answer", 1.0))
    reply(world)
    assert (HOME, False) not in out and (HOME, True) in out, out


# ------------------------------------------------------------------------------------------------ what the user is told
def test_the_copies_are_one_row_in_events_and_no_rescue(world):
    free()
    script(world, "home", r5=("answer", 1.0))
    _result, ctx, _ = reply(world)
    assert len(world.asked("home")) == 6
    assert len([r for _k, r in events() if "free keys" in r]) == 1, events()
    assert not [k for k, _r in events() if k in ("switch", "recovery")], events()
    assert ctx["facts"]["attempts"] == 1, "answered on its first request: no 'answered on request 5'"
    assert ctx["facts"]["sent"] == 6, "1.9.1.6: the agent is told every request that left"


@pytest.mark.parametrize("who", ["a copy", "another model"])
def test_the_agent_is_told_every_request_that_left(world, monkeypatch, who):
    """1.9.1.6 (2026-12-22, his Agent Zero): 5 were told and 11 had left; only the asks of the model that answered counted.
    The number the agent reads is held against the requests the providers received."""
    free()
    if who == "a copy":
        script(world, "home", r5=("answer", 1.0))
    else:
        K.set_fallback_models(NEXT)
        script(world, "home", r1=(busy, 0.3))
        world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    result, ctx, _ = reply(world)
    assert result[0] == "answer from " + ("home" if who == "a copy" else NEXT), result
    times = K._KA.Turns()
    monkeypatch.setattr(K, "_KAME_REPLY_TIMES", times)
    K._kame_time_of_step(type("Chat", (), {"id": "c"})(), ctx, 2.0)
    left = len(world.log)
    assert left > 3 and times.last("c")[0]["requests"] == left, (left, times.last("c"))


def test_the_panel_counts_the_copies_as_extra_requests(world):
    free()
    before = K._KH.SPEED_LEDGER.view()["hour"]
    script(world, "home", r3=("answer", 1.0))
    reply(world)
    hour = K._KH.SPEED_LEDGER.view()["hour"]
    assert hour["backup"] - before["backup"] == 3 and hour["race"] == before["race"]


# ------------------------------------------------------------------------------------------------ after a cut
JSON = '{"thoughts": ["The sky is blue because'      # how every reply of his Agent Zero chats begins


def cut_once(world, who, shown, at=0.5, after=0.5):
    """``who`` shows ``shown`` at ``at`` and then says 503, the first time it is asked."""
    real, n = world.serve, {"n": 0}

    async def serve(name, key, ctx):
        if name != who or n["n"]:
            return await real(name, key, ctx)
        n["n"] += 1
        rec = {"t": world.vt.elapsed(), "who": name, "key": key, "outcome": "open", "end": None, "cut": None}
        world.log.append(rec)
        await asyncio.sleep(at)
        await ctx["response_callback"](shown, shown)
        await asyncio.sleep(after)
        rec.update(outcome="cut by 503", end=world.vt.elapsed())
        raise busy()
    world.serve = serve


def test_a_cut_json_reply_is_written_again_by_the_next_model_at_once(world):
    """Agent Zero draws its screen from the whole text: the new answer takes the cut one's place, so the reply does not
    wait for the model that just failed, and nothing is glued into the open string (his chat of 2026-12-16)."""
    K.set_fallback_models(NEXT)
    free()
    cut_once(world, "home", JSON, at=0.5, after=3.0)
    script(world, "home", rest=(busy, 0.3))
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    screen = []
    result, _ctx, _ = reply(world, screen=screen)
    cut = next(r for r in world.asked("home") if r["outcome"] == "cut by 503")
    assert result[0] == f"answer from {NEXT}"
    assert world.asked(NEXT)[0]["t"] - cut["end"] < 0.2, "asked at once"
    assert screen == [JSON, f"words of {NEXT}"], "the new text alone, from its first word"
    assert [r for k, r in events() if k == "stitch" and "from the start" in r], events()


def test_a_cut_answer_is_continued_with_copies_of_its_own(world, monkeypatch):
    """Plain text stays on its model (the stitch); its continuation is asked at once, on several free keys as a first
    request is. Before it waited ten seconds after the 503, with half an answer on the screen."""
    monkeypatch.setattr(K, "AIMessage", lambda content: ("ai", content))
    K.set_fallback_models(NEXT)
    free()
    cut_once(world, "home", "The sky is blue because ", at=0.5, after=3.0)
    script(world, "home", r7=("answer", 1.0))             # four requests before the cut; after it the second copy
    t0 = world.vt.elapsed()
    result, _ctx, _ = reply(world)
    assert result[0] == "The sky is blue because words of home"
    assert len(world.asked("home")) == 8 and not world.asked(NEXT), "the continuation has copies too"
    assert world.vt.elapsed() - t0 == pytest.approx(4.5, abs=0.3), "3.5 s to the cut, 1 s to the next word"


def test_the_next_answer_is_kept_while_a_probe_of_the_old_race_is_still_heard(world):
    """Since 1.9.0.7: after a cut the new request joined the old race, whose winner was the cut one, so every good answer
    was thrown away while a probe of that race was still open (repro_cut_a0.py, defect A: 12 of 12)."""
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)
    world.vt.advance(D.PROBE_S[0] + 1.0)
    world.log.clear()
    world.plan["home"] = lambda key, n: ("answer", 25.0)                # the main's probe: silent for a while
    world.plan[NEXT] = world.plan[THIRD] = lambda key, n: ("answer", 1.2)
    cut_once(world, NEXT, JSON, at=1.0)
    t0 = world.vt.elapsed()
    result, _ctx, _ = reply(world, messages=("next question",))
    assert result[0] in (f"answer from {NEXT}", f"answer from {THIRD}")
    assert world.vt.elapsed() - t0 < 5.0
    assert sum(r["outcome"] == "cut" for r in world.asked(NEXT) + world.asked(THIRD)) == 0, "no good answer thrown away"
    probe = world.asked("home")
    assert len(probe) == 1 and probe[0]["outcome"] == "open", "the probe is heard on"
    world.vt.advance(30.0)
    assert K._kame_ledger_get().model_state(HOME)["state"] == "ok"
    assert probe[0]["outcome"] == "cut" and probe[0]["cut"] - probe[0]["t"] == pytest.approx(25.0, abs=0.5)
