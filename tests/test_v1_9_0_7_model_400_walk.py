"""1.9.0.7 A2: a model-specific 400 on the main model hands the reply over and never ends it.

The owner's Agent Zero, 2026-11-27/28 (``calls.jsonl``, 15 hydrogen rows; plan 7.10): each explicit-cache 400 reached the
carousel at the moment the LAST raced leg of that reply on a list model ended (503 storms, quota, timeouts: 1-260 s), and
the 1.9.0.6 walk (0019 A6) then found every list model blocked - just asked beside the reply, busy or skipped - and
raised the 400 to Agent Zero: "Critical error occurred, retrying...", the same again, and the reply ended. A walk also
never ran when the main model's thoughts had reached the page before its 400.

Now: the request goes to every list model before anything is raised; a list model that is only busy, resting or
throttled is waited for (it is not a refusal of the request); thoughts on the page are not an answer; and only when
every model refused the request itself is the FIRST model's error raised, once.

A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import pytest

from test_v1_9_0_6_never_stop import (  # noqa: F401  (fixtures are used by name)
    ONE_PROVIDER, flight, prov, reply, vt,
)
from test_v1_8_2_7_speed_fallback import Refusal, clean, make_ctx  # noqa: F401
from test_v1_8_4_3_quiet_guard import NEXT, THIRD, overloaded  # noqa: F401
import kame_engine as K

HERE = Path(__file__).resolve().parent


def thinking_config_400(who="home"):
    return Refusal(f"litellm.BadRequestError: GeminiException BadRequestError - {who}: thinking config is not "
                   "supported for this model", 400,
                   {"error": {"code": 400, "status": "INVALID_ARGUMENT",
                              "message": f"{who}: Thinking config is not supported for this model."}})


@pytest.fixture(autouse=True)
def forget_missing():
    K._KAME_MISSING.clear()
    yield
    K._KAME_MISSING.clear()


def script(prov, vt, plan, think_first=()):
    """plan: who -> a factory of the exception it raises (missing = the provider's own behaviour)."""
    original = prov.serve

    async def serve(who, ctx):
        if who in plan:
            prov.requests.append((vt.elapsed(), who))
            if who in think_first and ctx.get("reasoning_callback") is not None:
                await asyncio.sleep(0.5)
                await ctx["reasoning_callback"]("let me think", "let me think")
            await asyncio.sleep(0.05)
            raise plan[who]()
        return await original(who, ctx)

    prov.serve = serve


def asked(prov):
    return [w for _t, w in prov.requests]


def test_a_400_on_the_main_model_is_answered_by_the_next_model_with_no_error(vt, prov):
    K.set_fallback_models(ONE_PROVIDER)
    script(prov, vt, {"home": thinking_config_400})
    result, ctx, lines = reply(vt, prov)
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    assert result[0] == f"answer from {NEXT}"
    assert asked(prov).count("home") == 1
    assert not any("critical" in str(line).lower() for line in lines)


def test_every_model_refusing_raises_the_first_models_error_once(vt, prov):
    K.set_fallback_models(ONE_PROVIDER)
    script(prov, vt, {"home": thinking_config_400, NEXT: lambda: thinking_config_400("next"),
                      THIRD: lambda: thinking_config_400("third")})
    result, ctx, lines = reply(vt, prov)
    assert isinstance(result, BaseException)
    assert "home: thinking config" in str(result), str(result)
    assert sorted(asked(prov)) == sorted(["home", NEXT, THIRD])       # each model asked once, no more


def test_thoughts_shown_then_a_400_still_walks(vt, prov):
    """Plan 7.10: the main model's thoughts reached the page, then its 400 - the reply still moves on."""
    K.set_fallback_models(ONE_PROVIDER)
    script(prov, vt, {"home": thinking_config_400}, think_first=("home",))
    ctx, lines = make_ctx(prov.home)
    thoughts = []

    async def on_text(delta, full):
        lines.append(delta)

    async def on_think(delta, full):
        thoughts.append(delta)

    ctx["response_callback"], ctx["reasoning_callback"], ctx["tokens_callback"] = \
        K._kame_wrap_callbacks(ctx, on_text, on_think, None)
    ctx["flight"] = flight()
    try:
        result = vt.run(K._kame_carousel(None, ctx), limit=3600.0)
    except BaseException as exc:                        # noqa: BLE001 - the point is what comes out
        result = exc
    assert thoughts == ["let me think"], "the main model's thoughts reached the page first"
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    assert result[0] == f"answer from {NEXT}"


def test_a_400_while_the_list_is_busy_waits_for_the_list_and_never_ends_the_reply(vt, prov):
    """The owner's case: the main model refuses the request, the list models are in a 503 storm for 40 s. Busy is
    not a refusal of the request: the reply waits for them and is answered."""
    K.set_fallback_models(ONE_PROVIDER)
    prov.fail = overloaded
    prov.back_at = {NEXT: 40.0, THIRD: 40.0}
    script(prov, vt, {"home": thinking_config_400})
    result, ctx, lines = reply(vt, prov, limit=1800.0)
    assert not isinstance(result, BaseException), f"{type(result).__name__}: {result}"
    assert result[0] in (f"answer from {NEXT}", f"answer from {THIRD}")
    assert vt.elapsed() >= 39.0
    assert asked(prov).count("home") == 1, "the model that refused the request is not asked again in this reply"


@pytest.mark.skipif(not (HERE.parents[2] / "tools" / "fake_google.py").is_file(),
                    reason="the shared fake Google is not beside this port")
def test_cache400_on_the_harness_answers_every_call_with_no_critical_error():
    """A7's ``cache400`` (the owner's evening of 2026-11-27): every call answered, Agent Zero's monologue never sees
    an error."""
    tool = HERE.parent / "tools" / "scenario_a0.py"
    for seed in (0, 1, 2):
        proc = subprocess.run([sys.executable, "-B", str(tool), "--plugin", str(HERE.parent), "--scen", "cache400",
                               "--seed", str(seed), "--json"], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=180)
        line = [ln for ln in proc.stdout.splitlines() if '"summary": true' in ln]
        assert line, proc.stdout[-1500:] + proc.stderr[-2000:]
        inv = json.loads(line[-1])["inv"]
        assert inv["critical"] == 0 and inv["died"] == 0, (seed, inv)
        # 1.9.1.6: until 1.9.1.4 this read "cache400 <= 1". The race of 1.9.1.5 may have two requests out when the first
        # refusal arrives (seed 2: they left at 26.4 and 28.1 s, it came at 30.4); what is held is what is learned from it.
        assert inv["cache_after_refusal"] == 0, "hydrogen is remembered after its first cache refusal"
        if seed in (0, 1):
            assert inv["answers"] == inv["calls"], (seed, inv)
        else:
            # B0.6's fake (the quota per key and model): seed 2 has a 503 storm on every model that outlasts the
            # owner's 600 s patience for one call; 1.9.0.6 loses that call too, with two Critical errors. 1.9.0.7
            # keeps asking and the host's own stop ends it - never an error of KAME's
            turns = [json.loads(ln) for ln in proc.stdout.splitlines() if ln.startswith('{"turn"')]
            unanswered = [t for t in turns if t["outcome"] != "ok"]
            assert all(t["outcome"].startswith("stopped by the owner") for t in unanswered), unanswered
            assert inv["answers"] >= inv["calls"] - 1, (seed, inv)
