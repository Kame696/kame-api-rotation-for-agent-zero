"""1.9.1.1 K1 (owner point 117) on Agent Zero's copy of the core: an empty answer moves the call to the next model,
and the model waits behind in that conversation. His chat "PC Full Access", 2026-12-13 18:54-21:06: 46 empty answers
of gemini-4-hydrogen, three per Agent Zero call on three keys, then Agent Zero called again and KAME led hydrogen
again. The full sequence runs on both copies in hermes/tests/test_1_9_1_1_empty_next_model.py; here the engine's own
path: `cs.refused(EMPTY)` as kame_engine.py writes it, then the core's next action.
"""
from __future__ import annotations

import kame_decide as D

GOOGLE = "generativelanguage.googleapis.com"
H, M38 = "gemini:gemini-4-hydrogen", "gemini:gemini-3.8-flash"
KEYS = tuple(f"k{i:02d}" for i in range(14))


class _Clock:
    t = 1000.0

    def __call__(self):
        return self.t


class _Stats:
    def answer_rate(self, entry):
        return (0, 0)

    def first_word_q(self, entry, q):
        return None


def _cands():
    return [D.Candidate(entry=e, domain=GOOGLE, keys=KEYS, main=(e == H), reasoning=True) for e in (H, M38)]


def test_the_engine_s_empty_refusal_sends_the_next_model_and_holds_hydrogen_in_the_chat():
    clk = _Clock()
    ldg = D.Ledger(clk, lambda: 1795655580.0 + clk.t)
    cs = D.CallState(conv="pc-full-access", started_at=clk.t)
    act = D.next_action(cs, _cands(), ldg, _Stats(), clk.t)
    assert act.entry == H
    ldg.sent(act.entry, act.key, cs.conv, GOOGLE, at=clk.t, role=act.role)
    cs.open(act, act.key, clk.t)
    clk.t += 12.0
    cs.refused(D.Refusal(D.EMPTY, H, act.key, at=clk.t), leg=cs.legs[0])        # kame_engine.py's empty branch
    assert D.next_action(cs, _cands(), ldg, _Stats(), clk.t).entry == M38
    assert ldg.empty_until(H, "pc-full-access", clk.t) == clk.t + D.EMPTY_HOLD_S <= clk.t + D.EMPTY_HOLD_MAX_S
    assert cs.empty_entries() == {H}
    nxt = D.CallState(conv="pc-full-access", started_at=clk.t + 30.0)
    assert dict((c.entry, w) for c, w in D.rank(_cands(), ldg, _Stats(), clk.t + 30.0, call=nxt))[H] == D.R_EMPTY
    assert D.R_EMPTY in D.USABLE


# -- the Agent Zero walk itself, on the virtual clock (no Agent Zero, no network) -------------------------------------
import json  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from test_v1_9_0_7_decide_wiring import HOME, NEXT, NEXT_ID, reply, settings_back, vt, world  # noqa: F401,E402
from test_v1_9_0_7_walk_refused_copies import clean_pool  # noqa: F401,E402 (autouse)
import kame_engine as K  # noqa: E402


def _home_says_nothing(world):
    serve = world.serve

    async def serve_empty(who, key, ctx):
        if who == "home":
            world.log.append({"t": world.vt.elapsed(), "who": who, "key": key, "outcome": "empty", "end": None,
                              "cut": None})
            await __import__("asyncio").sleep(5.0)              # his empties took 5-38 s
            return ("", "")
        out = await serve(who, key, ctx)
        return SimpleNamespace(response=out[0], reasoning="", finish_reason="stop",
                               usage={"prompt_tokens": 1200, "completion_tokens": 9,
                                      "prompt_tokens_details": {"cached_tokens": 1024}})
    world.serve = serve_empty


def test_the_walk_asks_the_next_model_after_one_empty_answer_and_the_row_says_why(world, settings_back, tmp_path):
    K.set_fallback_models(NEXT)
    _home_says_nothing(world)
    result, _ctx, _ = reply(world)
    assert getattr(result, "response", None) == f"answer from {NEXT}"
    assert len(world.asked("home")) == 1, world.log                      # before: three keys of hydrogen, 5-38 s each
    rows = [json.loads(x) for x in (tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    won = [r for r in rows if r.get("outcome") == "ok" and r.get("identity") == NEXT_ID]
    assert won and won[-1]["tokens_cached"] == 1024 and won[-1]["finish"] == "stop"   # _kame_walk_finish's row
    assert set(K._KJ.USAGE_FIELDS) >= {"tokens_in", "tokens_cached", "finish"}


def test_the_next_reply_of_that_chat_starts_on_the_next_model(world, settings_back):
    K.set_fallback_models(NEXT)
    _home_says_nothing(world)
    reply(world)
    n = len(world.asked("home"))
    reply(world)
    assert len(world.asked("home")) == n, world.log                      # held behind in this conversation


def test_k3_on_this_copy():
    """K3 (`_calm_key`) on Agent Zero's copy; the full cases run on both copies in
    hermes/tests/test_1_9_1_1_speed_memory.py."""
    class Words(_Stats):
        def answer_rate(self, entry):
            return (40, 40) if entry == H else (0, 0)

        def first_word_q(self, entry, q):
            w = [4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 20.0, 30.0] if entry == H else [2.0, 2.5, 3.0, 3.5, 4.0]
            return w[min(len(w) - 1, int(len(w) * q))]
    assert D._calm_key(_cands()[1], Words(), 1)[0] == 1               # cold in 3 h, its first words remembered
