"""1.9.0.7 A4 (plan H9 = A4): every leg in calls.jsonl.

Every request of a call writes exactly one row when it ends - the lead, every leg, a probe - with the additive fields
``role`` (lead, leg, probe, retry; ``aux`` for a background job), ``entry`` (the model asked), ``conv`` (8 hex of
the conversation), ``bucket`` (its quota bucket) and, for a leg that lost, ``ms_to_first_sign`` when it had one. The
fields every row had keep their values (``outcome`` ``ok`` for the answer, ``refused`` + kind for a refusal; a loser
is ``lost``, a leg closed by the user's stop ``user_stop``). Never a key, never a word of the text.

A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import json

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, clean  # noqa: F401
from test_v1_9_0_7_decide_wiring import (  # noqa: F401  (fixtures are used by name)
    HOME, NEXT, NEXT_ID, THIRD, THIRD_ID, busy, reply, vt, world,
)
import kame_engine as K

OLD_FIELDS = ("at", "host", "call", "identity", "key", "attempt", "channel", "task", "outcome", "kind", "status",
              "ms_to_first_sign", "ms_to_first_text", "ms_total", "ms_elapsed_before", "ms_pool_waited_before")


@pytest.fixture
def rows_on(world, monkeypatch, tmp_path):
    monkeypatch.setattr(K._KJ, "TIMINGS_ON", True)
    monkeypatch.delenv("KAME_CALL_TIMINGS_DISABLED", raising=False)

    def rows():
        path = tmp_path / "calls.jsonl"
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows


@pytest.fixture
def warm(monkeypatch, tmp_path):
    """Model health on (the old suites run with it off), with first words learned for the list."""
    monkeypatch.delenv("KAME_NO_REMEMBERED_TROUBLE", raising=False)
    K._KMH.HEALTH.configure(directory=tmp_path, calls_path=tmp_path / "no-calls.jsonl")

    def teach(entry, seconds, n=6):
        for reasoning in (False, True):
            for i in range(n):
                K._KMH.HEALTH.note_first_word(entry, reasoning, seconds, now=1_800_000_000.0 - 100 + i)
    yield teach
    K._KMH.HEALTH.configure(directory=tmp_path, calls_path=tmp_path / "no-calls.jsonl")


def test_a_three_leg_race_writes_three_rows_with_one_call_id(world, rows_on, warm):
    K.set_fallback_models(f"{NEXT}\n{THIRD}")
    warm(NEXT_ID, 1.0)
    warm(THIRD_ID, 1.0)
    world.plan["home"] = lambda key, n: ("answer", 300.0)
    world.plan[NEXT] = lambda key, n: ("answer", 300.0)
    world.plan[THIRD] = lambda key, n: ("answer", 1.0)
    result, ctx, _ = reply(world)
    assert result[0] == f"answer from {THIRD}"
    rows = [r for r in rows_on() if r.get("record_type") != "close"]
    assert len(rows) == 3, rows
    assert len({r["call"] for r in rows}) == 1
    by_entry = {r["entry"]: r for r in rows}
    assert by_entry[HOME]["role"] == "lead" and by_entry[HOME]["outcome"] == "lost"
    assert by_entry[NEXT_ID]["role"] == "leg" and by_entry[NEXT_ID]["outcome"] == "lost"
    assert by_entry[THIRD_ID]["role"] == "leg" and by_entry[THIRD_ID]["outcome"] == "ok"
    assert all(len(r["conv"]) == 8 for r in rows)
    ledger = K._kame_ledger_get()
    for entry in (HOME, NEXT_ID, THIRD_ID):              # each row names its own entry's bucket, as the ledger has it
        assert by_entry[entry]["bucket"] == ledger.bucket_of(entry), entry


def test_a_probe_writes_its_row(world, rows_on):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)                                   # the main model said 503: busy, its probe due in 60 s
    world.vt.advance(61.0)
    world.log.clear()
    world.plan["home"] = lambda key, n: ("answer", 1.0)
    world.plan[NEXT] = lambda key, n: ("answer", 20.0)
    result, ctx, _ = reply(world, messages=("next question",))
    rows = [r for r in rows_on() if r.get("record_type") != "close"]
    probes = [r for r in rows if r.get("role") == "probe"]
    assert probes and probes[-1]["entry"] == HOME, rows[-3:]
    assert result[0] == "answer from home", "the busy main model asked beside the reply came back and won"


def test_a_refused_leg_keeps_the_old_fields_and_values(world, rows_on):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)
    rows = [r for r in rows_on() if r.get("record_type") != "close"]
    refused = [r for r in rows if r["outcome"] == "refused"]
    assert refused and refused[0]["kind"] == "server" and refused[0]["status"] == 503
    for r in rows:
        assert all(name in r for name in OLD_FIELDS), r
        assert r["identity"] == r["entry"]
        assert r["role"] in ("lead", "leg", "probe", "retry")


def test_no_key_and_no_text_in_any_row(world, rows_on):
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: ("answer", 300.0)
    world.plan[NEXT] = lambda key, n: ("answer", 1.0)
    reply(world, messages=("a secret question nobody may log",))
    text = json.dumps(rows_on())
    assert all(k not in text for k in KEYS)
    assert "secret question" not in text and "words of" not in text and "answer from" not in text


def test_a_thinking_leg_closes_the_silent_one_and_both_requests_are_written(world, rows_on):
    """A leg that thinks first is the provisional winner and closes the silent lead (L7's quiet guard): the lead's
    request is written as ``lost``, the thinking leg's row (it answered) keeps its ``ms_to_first_sign``."""
    import asyncio
    K.set_fallback_models(NEXT)
    real = world.serve

    async def serve(who, key, ctx):
        if who == NEXT:
            rec = {"t": world.vt.elapsed(), "who": who, "key": key, "outcome": "open", "end": None, "cut": None}
            world.log.append(rec)
            await asyncio.sleep(0.5)
            if ctx.get("reasoning_callback") is not None:
                await ctx["reasoning_callback"]("thinking", "thinking")
            await asyncio.sleep(2.0)
            await ctx["response_callback"]("words", "words")
            rec.update(outcome="answered", end=world.vt.elapsed())
            return (f"answer from {who}", "")
        return await real(who, key, ctx)

    world.serve = serve
    world.plan["home"] = lambda key, n: ("answer", 300.0)
    from test_v1_8_2_7_speed_fallback import make_ctx

    ctx, lines = make_ctx(world.home)

    async def on_text(delta, full):
        lines.append(delta)

    async def on_think(delta, full):
        return None
    ctx["response_callback"], ctx["reasoning_callback"], ctx["tokens_callback"] =         K._kame_wrap_callbacks(ctx, on_text, on_think, None)
    ctx["identity"] = HOME
    K._get_identity_state(HOME, KEYS)
    result = world.vt.run(K._kame_carousel(None, ctx), limit=3600.0)
    assert result[0] == f"answer from {NEXT}"
    rows = [r for r in rows_on() if r.get("record_type") != "close"]
    by_entry = {r["entry"]: r for r in rows}
    assert len(rows) == 2, rows
    assert by_entry[HOME]["outcome"] == "lost" and by_entry[HOME]["role"] == "lead"
    assert by_entry[NEXT_ID]["outcome"] == "ok" and by_entry[NEXT_ID]["role"] == "leg"
    assert by_entry[NEXT_ID]["ms_to_first_sign"] is not None and by_entry[NEXT_ID]["ms_to_first_sign"] >= 400


def test_a_probes_daily_429_is_its_own_models_and_keys_and_the_leads_key_keeps_its_day(world, rows_on, monkeypatch):
    """The owner's standing facts (2026-11-30): a probe's refusal belongs to the probe's model and key, never to the call's
    lead. 1.9.0.6 recorded a probe's daily 429 on 3.6-flash under the call's 3.5-flash and rested a 3.5 key for an
    hour. Here the main model (3.6) said 503, the reply moved to 3.5, and 3.6's probe beside the next reply is refused
    with a daily 429: the ledger, the pool's rests, calls.jsonl and refusals.jsonl all say 3.6 and the probe's own
    key; the 3.5 lead's key keeps its day and its rest, and the reply is answered by 3.5."""
    import json as _json
    from test_v1_9_0_7_decide_wiring import daily
    monkeypatch.setattr(K._KJ, "RECORDER_ON", True)
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (busy, 0.2)
    reply(world)                                   # 3.6 said 503: busy, its probe due in 60 s; 3.5 answered
    world.vt.advance(61.0)
    world.log.clear()
    world.plan["home"] = lambda key, n: (lambda: daily("gemini-3.6-flash"), 0.5)
    world.plan[NEXT] = lambda key, n: ("answer", 5.0)
    result, ctx, _ = reply(world, messages=("next question",))
    assert result[0] == f"answer from {NEXT}"
    probe = [r for r in world.asked("home")]
    lead = [r for r in world.asked(NEXT)]
    assert len(probe) == 1 and lead, world.log
    probe_key, lead_key = probe[0]["key"], lead[0]["key"]
    assert probe_key != lead_key, "never two legs of one call on one key (L8)"

    ledger = K._kame_ledger_get()
    fp_probe, fp_lead = K._kame_key_fp(probe_key), K._kame_key_fp(lead_key)
    assert ledger.spent(fp_probe, ledger.bucket_of(HOME)), "the probe's own key, on the probe's own model"
    assert not ledger.spent(fp_lead, ledger.bucket_of(NEXT_ID)), "the lead's key keeps its day"
    assert ledger.rest_until(fp_lead, ledger.bucket_of(NEXT_ID)) <= K.time.monotonic()

    health = K._KAME_KEY_HEALTH
    now = K.time.time()

    def held(identity, key):
        kd = ((health.get(identity) or {}).get("keys") or {}).get(key) or {}
        return float(kd.get("model_until", 0) or 0) > now or float(kd.get("sick_until", 0) or 0) > now

    assert held(HOME, probe_key), "the probe's key rests on 3.6"
    assert not held(NEXT_ID, lead_key) and not held(NEXT_ID, probe_key), "no 3.5 key rests for 3.6's refusal"

    rows = [r for r in rows_on() if r.get("record_type") != "close" and r.get("kind") == "daily"]
    assert rows and all(r["entry"] == HOME and r["identity"] == HOME and r["role"] == "probe" for r in rows), rows
    import os
    from pathlib import Path
    path = Path(os.environ["KAME_DATA_DIR"]) / K._KJ.REFUSALS_FILE
    refusals = [_json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    daily_rows = [r for r in refusals if r.get("kind") == "daily"]
    assert daily_rows and all(r["model"] == HOME.split(":", 1)[1] for r in daily_rows), daily_rows
    assert all(r["key"] == K._KJ.fingerprint(probe_key) for r in daily_rows)
