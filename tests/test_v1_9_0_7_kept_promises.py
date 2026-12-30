"""1.9.0.7 A3: the promises of 1.9.0.6 tests retired in tests/RETIRED_v1_9_0_7.md, kept under the decision core's rules.

* Many conversations at once never wait for each other (test_v1_9_0_6_concurrency A1). The old test sent twelve
  copies of ONE conversation ("hello") at once; Google refuses identical copies (plan 1.2), so the core spaces copies
  of one conversation on one domain by ``MIN_COPY_GAP_S``. Twelve different conversations still all leave at once.
* A long wait never ends the reply and keeps the chat line (test_v1_9_0_6_never_stop "two hours"). A key whose day is
  spent skips its bucket until the bucket's reset (plan 1.1 ``day_spent``, 1.5), so the reply waits for the reset,
  says so all along, and answers after it.
* One reply never floods a provider that refuses identical copies (test_v1_9_0_6_identical_payload "07:43"). The
  core holds the conversation off Google for ``LOCK_HOLD_S`` after a refused copy (plan 1.1 ``identical_lock``)
  instead of 1.9.0.6's 2-30 s pace: a handful of requests, and the answer once the lock is over.

A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import asyncio
import time
import types

import pytest

from test_v1_8_2_7_speed_fallback import ID, KEYS, Refusal, clean, fake_models, make_ctx  # noqa: F401
from test_v1_9_0_6_concurrency import CHATS, REQUEST_S, SUBS, assert_all_answered, fleet, run_all  # noqa: F401
from test_v1_9_0_6_identical_payload import Google
from test_v1_9_0_6_never_stop import flight, prov  # noqa: F401  (fixtures are used by name)
from kame_vclock import vt  # noqa: F401
import kame_decide as D
import kame_engine as K


def test_twelve_conversations_at_once_all_answer_and_nobody_waits_for_anybody(vt, fleet):
    jobs, lines = [], []
    for n in range(CHATS + SUBS):
        ctx, forwarded = make_ctx(fleet.home)
        ctx["messages"] = [f"conversation {n}: hello"]

        async def one(ctx=ctx, n=n):
            K._KAME_CURRENT_AGENT.set(types.SimpleNamespace(number=0 if n < CHATS else n, context=None))
            return await K._kame_carousel(None, ctx)

        jobs.append(one())
        lines.append(forwarded)
    results = run_all(vt, fleet, jobs)
    assert_all_answered(results)
    assert vt.elapsed() < 2 * REQUEST_S, f"serialized: {vt.elapsed():.1f} s for 12 parallel requests of {REQUEST_S} s"
    assert fleet.held == [], f"a KAME lock was held while a request was suspended: {fleet.held[:5]}"
    assert all(line for line in lines)


def test_copies_of_one_conversation_are_spaced_not_refused(vt, fleet):
    """The same conversation four times at once: every one answers. decisions/0003: MIN_COPY_GAP_S separates two
    copies of ONE call on one model, so four calls no longer wait for each other (they were spaced 3 gaps before;
    the owner's calls show no identical refusal tied to that spacing)."""
    jobs = []
    for n in range(4):
        ctx, _ = make_ctx(fleet.home)
        jobs.append(K._kame_carousel(None, ctx))
    results = run_all(vt, fleet, jobs)
    assert len(results) == 4 and all(isinstance(r, tuple) and r[0].startswith("answer from") for r in results), results
    assert vt.elapsed() < 3 * D.MIN_COPY_GAP_S - 0.1


def test_a_day_spent_on_every_key_waits_for_the_retest_with_the_line_on_and_answers(vt, prov):
    """B0.6 (the quota is per key and model, re-tested): every key's day is spent on the model; the reply waits with
    the chat line on, asks each key again less and less often (1.9.1.5; until 1.9.1.4 once per re-test interval,
    ``daily_quota_cooldown_seconds``, stock 3600 s), and answers when the provider is back. The provider's stated return time is
    display only. (Rewritten from this file's own Pacific-midnight version, which the core no longer has.)"""
    back = 2 * D.DAILY_COOLDOWN_S - 600.0           # the provider is back after the first re-test, before the second
    K.set_wait_notice(True)
    K._get_identity_state(ID, KEYS)
    prov.fail = lambda: Refusal("Error code: 429", 429, {"error": {
        "code": 429, "status": "RESOURCE_EXHAUSTED", "message": "You exceeded your current quota for today.",
        "details": [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
            {"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}})
    prov.back_at = {"home": back}
    ctx, lines = make_ctx(prov.home)
    ctx["flight"] = flight()
    samples = []

    async def watch():
        while True:
            await asyncio.sleep(600.0)
            samples.append((vt.elapsed(), ctx.get("status_text")))

    async def run():
        watcher = asyncio.ensure_future(watch())
        try:
            return await K._kame_carousel(None, ctx)
        finally:
            watcher.cancel()

    try:
        result = vt.run(run(), limit=4 * D.DAILY_COOLDOWN_S)
    except BaseException as exc:                              # noqa: BLE001
        result = exc
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    assert result[0] == "answer from home"
    assert back - 5 <= vt.elapsed() <= 2 * D.DAILY_COOLDOWN_S + 700, vt.elapsed()
    waiting = [(t, s) for t, s in samples if t < back - 700]
    assert len(waiting) >= 3 and all(s for _t, s in waiting), f"the chat line went blank: {waiting[:3]}"
    asked = [t for t, who in prov.requests if who == "home"]
    # 1.9.1.5 (decisions/0011, RULES F12): a day does not close at once, so a spent key is asked again after SPENT_AGAIN_S,
    # then after twice as long each time, SPENT_AGAIN_MAX_S at most. Until 1.9.1.4: once per re-test interval.
    allowed, at = 0, 0.0
    while at < D.DAILY_COOLDOWN_S - 5:
        at += min(D.SPENT_AGAIN_MAX_S, D.SPENT_AGAIN_S * 2.0 ** allowed)
        allowed += 1
    per_interval = len([t for t in asked if t < D.DAILY_COOLDOWN_S - 5])
    assert per_interval <= allowed * len(KEYS), f"{per_interval} requests in the first hour: {allowed} per key at most"
    late = len([t for t in asked if D.DAILY_COOLDOWN_S / 2 <= t < D.DAILY_COOLDOWN_S - 5])
    assert late <= per_interval / 3, f"{late} of {per_interval} in the second half hour: they must thin out"
    assert vt.elapsed() <= back + D.SPENT_AGAIN_MAX_S + 5, "a key is asked within SPENT_AGAIN_MAX_S of the provider's return"


def test_a_provider_refusing_identical_copies_is_not_flooded_and_the_reply_answers(vt):
    g = Google(vt)
    ctx, _ = make_ctx(g.attempt())
    result = vt.run(K._kame_carousel(None, ctx), limit=300)
    assert result[0] == "answer"
    assert len(g.sent) <= 4, f"{len(g.sent)} requests: {g.sent}"
    assert vt.elapsed() <= D.LOCK_HOLD_S + 10.0, "answered once the lock was over"


# -- promises of 1.8.2.7 / 1.8.2.9 / 1.8.4.0 suites retired with the old race and the 1.8.x 503 rotation -----------

@pytest.mark.parametrize("listed", ["groq/llama-3.3-70b", ""], ids=["a list", "no list"])
def test_text_on_the_screen_keeps_the_reply_on_its_model_through_a_busy_answer(vt, fake_models, listed):
    """1.8.2.7 H3: once words reached the screen their own model goes on with them (the stitch), even when its next request
    says 503. With no other model that is asked again on the core's retry clock (model_busy). CHANGED ON PURPOSE in 1.9.1.9
    (hermes/decisions/0038, RULES P26): with a list, the next model goes on after ``CUT_OWN_S``. Until then this test said
    the list model was never asked: the rule that held a reply of the owner's for 154 s."""
    K.set_fallback_models(listed)
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        if len(calls) == 1:
            await ctx["response_callback"]("Hel", "Hel")
            raise Refusal("Error code: 503", 503, {"error": {"message": "overloaded"}})
        if len(calls) == 2:
            raise Refusal("Error code: 503", 503, {"error": {"message": "overloaded"}})
        await ctx["response_callback"]("lo", "Hello")
        return ("Hello", "")

    ctx, lines = make_ctx(attempt)
    result = vt.run(K._kame_carousel(None, ctx), limit=600)
    if listed:              # (no message types here, so nothing is joined: the text is in test_v1_9_1_9_cut_answer_moves_on)
        assert fake_models and vt.elapsed() <= calls[0] + D.CUT_OWN_S + 1.0, "the next model went on"
        K.set_fallback_models("")
        return
    assert result[0].endswith("lo") or result[0] == "Hello"
    assert len(calls) == 3, "the same model, asked again on its clock"
    # the list cannot take this reply, so the clock is the one-model retry clock (15 s, then 30 s), not the list's
    # probe clock (60 s, then 120 s: 1.9.0.7 before the fix, three minutes for a reply already on the screen)
    assert calls[1] - calls[0] <= D.ONLY_RETRY_S[0] + 1.0 and calls[2] - calls[1] <= D.ONLY_RETRY_S[1] + 1.0, calls
    K.set_fallback_models("")


def _overloaded():
    return Refusal("Error code: 503", 503, {"error": {"code": 503, "status": "UNAVAILABLE", "message": "overloaded"}})


def test_an_unbudgeted_call_keeps_asking_a_busy_model_and_never_gets_a_background_stop(vt):
    """1.8.2.9 E7: the chat and a job nobody vetted are never budgeted: no KameAuxTimeout, the model is asked again
    on the core's retry clock until it answers (a 503 moves to another model; with none, the same one is retried)."""
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        if vt.elapsed() < 200.0:
            raise _overloaded()
        await ctx["response_callback"]("ok", "ok")
        return ("answer", "")

    ctx, _ = make_ctx(attempt)                    # a "Chat" call: never budgeted
    result = vt.run(K._kame_carousel(None, ctx), limit=900)
    assert result[0] == "answer"
    # on the retry path's cap: decisions/0007 set it to 10 s, below the one-model clock's first 15 s (red since then:
    # the 0007 build ran the Hermes tests only)
    gap = min(D.ONLY_RETRY_S[0], D.RETRY_CAP_S)
    assert len(calls) >= 4 and all(b - a >= gap - 0.1 for a, b in zip(calls, calls[1:-1])), calls


def test_a_reserve_key_is_never_a_leg():
    """1.8.4.0 E4/R1: a reserve key is used last, and never for a request beside the reply: the walk's pick gives a leg
    no reserve key (and the candidates of a call with legs open leave them out), while the lead may still take it."""
    K.set_key_reserve(K._key_short_id(KEYS[1]))
    try:
        K._get_identity_state(ID, KEYS[:2])
        entry = K._KameWalkEntry(ID, None, KEYS[:2], "host", lambda key: None)
        reserve_fp = entry.fp[KEYS[1]]
        assert K._kame_walk_pick(entry, (reserve_fp,), "leg") is None
        assert K._kame_walk_pick(entry, (reserve_fp,), "lead") == KEYS[1]
        cands = K._kame_walk_candidates([entry], K._kame_ledger_get(), False, legs_open=True)
        assert reserve_fp not in cands[0].keys
    finally:
        K.set_key_reserve("")


def test_neither_journal_is_written_while_the_shared_lock_is_held(monkeypatch, tmp_path):
    """test_v1_9_0_6_concurrency A1 (its closed-door step is gone with the door, plan 1.1 model_busy): a refusal, an
    answer and a thaw write pool-health.json, and a refusal in the decision ledger writes ledger.json. None of those
    writes runs inside _KAME_LOCK - a slow disk would freeze every context at the lock."""
    import kame_journal as J
    monkeypatch.setenv("KAME_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(J, "SHARE_HEALTH_ON", True)
    J._reset_for_tests()
    K._KAME_KEY_HEALTH.clear()
    K._get_identity_state(ID, KEYS[:3])
    inside = []
    real_health, real_ledger = J._flush_health, J._ledger_flush

    def spy_health(force=False):
        if K._KAME_LOCK.locked():
            inside.append("pool-health.json")
        return real_health(force)

    def spy_ledger():
        if K._KAME_LOCK.locked():
            inside.append("ledger.json")
        return real_ledger()

    monkeypatch.setattr(J, "_flush_health", spy_health)
    monkeypatch.setattr(J, "_ledger_flush", spy_ledger)
    K._mark_key_health(ID, KEYS[0], success=False, delay=30.0, kind="server")
    K._mark_key_health(ID, KEYS[0], success=True)
    K._mark_key_health(ID, KEYS[1], success=False, delay=60.0, kind="server")
    K._thaw_server_cooled_keys(ID, KEYS[2])
    ledger = K._kame_ledger_get()
    ledger.refused(D.Refusal(D.MINUTE_SPENT, ID, "k1", at=time.monotonic(), retry_after_s=30.0), "c" * 16, "host")
    K._kame_ledger_touch()
    K.reset_pool()                                   # Clear pool writes the ledger at once
    assert inside == [], f"written inside _KAME_LOCK: {inside}"
    assert (tmp_path / J.HEALTH_FILE).exists(), "the holds still reach the disk (after the lock is released)"
    assert (tmp_path / J.LEDGER_FILE).exists(), "the ledger reaches the disk too"


def test_every_surfaced_event_the_walk_writes_carries_the_text_and_the_class():
    """test_v1_9_0_3_surfaced counted six call sites of the 1.9.0.6 carousel; the walk has its own (four). The promise
    is per call: each one carries the provider's words (``detail``) and the error's class (``error_type``)."""
    from pathlib import Path
    from test_v1_9_0_3_surfaced import _calls
    source = (Path(__file__).resolve().parent.parent / "kame_engine.py").read_text(encoding="utf-8")
    calls = _calls(source, '_kame_event("surfaced"')
    assert calls, "the walk hands errors to Agent Zero somewhere"
    for call in calls:
        assert "detail=" in call and "error_type=" in call, call


def test_an_empty_answer_on_a_one_key_user_asks_the_same_key_again_and_never_waits_forever(vt):
    """1.0.6 / 1.0.9 (the empty-answer budget, unchanged by plan 1.1): an empty answer moves to the next key; a user
    with one key gets the same key again, bounded by the budget. tools/chaos.py found 1.9.0.7's first walk waiting for
    ever here: the core marks the key bad for the call and nothing else was left to ask."""
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        if len(calls) == 1:
            return ("", "")
        await ctx["response_callback"]("Hello", "Hello")
        return ("Hello", "")

    ctx, _ = make_ctx(attempt, keys=KEYS[:1])
    result = vt.run(K._kame_carousel(None, ctx), limit=600)
    assert result[0] == "Hello" and len(calls) == 2 and vt.elapsed() < 10.0, (calls, vt.elapsed())


def test_every_answer_empty_returns_the_empty_answer_after_the_budget(vt):
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        return ("", "")

    ctx, _ = make_ctx(attempt, keys=KEYS[:1])
    result = vt.run(K._kame_carousel(None, ctx), limit=3600)
    assert result == ("", "") and 2 <= len(calls) <= K._KAME_EMPTY_RETRY_BUDGET + 1, calls


def test_text_on_the_screen_then_an_empty_answer_on_the_only_key_is_asked_again(vt):
    """tools/chaos.py seed 1: an answer cut after "Hello ", its continuation answers with nothing at all."""
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        if len(calls) == 1:
            await ctx["response_callback"]("Hello ", "Hello ")
            raise ConnectionError("peer closed connection without sending complete message body")
        if len(calls) == 2:
            return None
        await ctx["response_callback"]("world", "world")
        return ("world", "")

    ctx, _ = make_ctx(attempt, keys=KEYS[:1])
    result = vt.run(K._kame_carousel(None, ctx), limit=3600)
    assert result is not None and len(calls) == 3 and vt.elapsed() < 120.0, (calls, vt.elapsed())


def _bad_key():
    """A bare 401: ambiguous (a proxy, an expiring token), so the key rests and is asked again (1.6.0.1)."""
    return Refusal("Error code: 401 - Unauthorized", 401, None)


def _dead_key():
    """The provider's own words that this is not a key: retired on sight (1.6.0.1)."""
    return Refusal("Error code: 400", 400, {"error": {"code": 400, "status": "INVALID_ARGUMENT",
                                                      "message": "API key not valid. Please pass a valid API key."}})


def test_a_one_key_user_whose_key_is_refused_once_is_asked_again_after_its_rest(vt):
    """Plan 1.1 credential: today's handling, unchanged - the key rests on the pool's own time and is asked again.
    tools/chaos.py found 1.9.0.7's first walk waiting for ever: the call's mark left nothing to ask."""
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        if len(calls) == 1:
            raise _bad_key()
        await ctx["response_callback"]("Hello", "Hello")
        return ("Hello", "")

    ctx, _ = make_ctx(attempt, keys=KEYS[:1])
    result = vt.run(K._kame_carousel(None, ctx), limit=3600)
    assert result[0] == "Hello" and len(calls) == 2, calls
    assert calls[1] - calls[0] <= K._KAME_REFUSAL_REST_S + 2.0, calls


@pytest.mark.parametrize("refusal, retired_after", [(_bad_key, 3), (_dead_key, 1)], ids=["bare 401", "not a key"])
def test_a_key_refused_at_the_door_until_it_is_retired_hands_the_error_back(vt, refusal, retired_after):
    """1.8.x's escape hatch, kept: with every key retired, the provider's own error comes back, as with no plugin
    installed, with the hint that retrying will not help. Never a wait for ever."""
    calls = []

    async def attempt(owner, key, ctx):
        calls.append(vt.elapsed())
        raise refusal()

    ctx, _ = make_ctx(attempt, keys=KEYS[:1])
    try:
        result = vt.run(K._kame_carousel(None, ctx), limit=6 * 3600)
    except BaseException as exc:            # noqa: BLE001 - the point is what comes out
        result = exc
    assert isinstance(result, Refusal), result
    assert "Retrying will not help" in str(result)
    assert len(calls) == retired_after, calls
