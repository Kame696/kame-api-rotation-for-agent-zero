"""1.9.1.7 in Agent Zero, through the real walk (the core's own rules: test_v1_9_1_7_never_silent.py; the same in Hermes:
``hermes/tests/test_1_9_1_7_walk_never_silent.py``).

The owner's evening of 2026-12-24: every key's day over, then "overloaded" from the model in the same reply. The next request
was the end of the first hour. A virtual clock, no network."""
from __future__ import annotations

from test_v1_9_1_5_walk_fan import (HOME, KEYS, THE_RULE, D, K, busy, clean, day, free, plain_world, reply,  # noqa: F401
                                    script, vt, world)


def test_a_model_busy_after_every_day_over_is_asked_on_and_answers(world, monkeypatch):  # noqa: F811
    monkeypatch.setattr(D, "_race_leg", THE_RULE)
    ldg = free()
    for k in KEYS:
        ldg.refused(D.Refusal(D.DAY_SPENT, HOME, K._kame_key_fp(k), ldg.clock(), free="*", limit=20, retry_after_s=36000.0),
                    "old", "google")
        K._kame_decide_failure(HOME, k, day())
    world.vt.advance(60.0)
    script(world, "home", r1=(busy, 0.4), r2=(day, 0.4), r3=(busy, 0.4), r4=("answer", 1.0))
    t0 = world.vt.elapsed()
    result, _ctx, _ = reply(world)
    home = world.asked("home")
    assert result[0] == "answer from home", result
    assert world.vt.elapsed() - t0 < 60.0, "the model is left alone ten seconds after each 503, not an hour"
    assert len(home) == 4 and all(b["t"] >= a["end"] - 0.01 for a, b in zip(home, home[1:])), home
