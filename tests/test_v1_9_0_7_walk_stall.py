"""1.9.0.7 S1 in the Agent Zero walk (decisions/0005): the owner's live A/B of 2026-12-04, on the virtual clock.

The main said 503 at once, then the next two models said nothing while the third answered in about 1 s; the reply's
first word came when a hung request ended. A stalled reply (every open request silent past twice its late point:
cold, 2 x 12 s) now asks its next model past the leg share, the call's copies cap and the core's three-request cap,
up to MAX_STALL_LEGS times per reply (one until decisions/0008, 2026-12-06), each once the newest is silent past that
point. The user's ``hedge_max_legs`` still holds it when the user lowered it. decisions/0008 (R7): the main's first
503 also asks its other key once, beside the next model; in this storm that key is refused too.

A virtual clock (kame_vclock.py). No Agent Zero installation, no network.
"""
from __future__ import annotations

from test_v1_9_0_7_decide_wiring import busy, reply, settings_back, vt, world  # noqa: F401 (fixtures by name)
from test_v1_9_0_7_walk_refused_copies import clean_pool  # noqa: F401 (autouse: no key rest left by another test)
import kame_decide as D
import kame_engine as K

L1, L2, L3, L4 = ("google/gemini-3.8-flash", "google/gemini-3.7-flash", "google/gemini-3.5-flash",
                  "google/gemini-2.5-flash")


def storm(world, silent, fast):
    """The main refuses with a 503 in 1 s; ``silent`` models hang for 120 s; ``fast`` answers in 1 s."""
    K.set_fallback_models("\n".join((L1, L2, L3, L4)))
    world.plan["home"] = lambda key, n: (busy, 1.0)
    for who in silent:
        world.plan[who] = lambda key, n: ("answer", 120.0)
    world.plan[fast] = lambda key, n: ("answer", 1.0)


def most_open(world):
    opened = sorted([(r["t"], 1) for r in world.asked()] + [((r["end"] or 1e9), -1) for r in world.asked()])
    most = run = 0
    for _t, step in opened:
        run += step
        most = max(most, run)
    return most


def at(world, who):
    return world.asked(who)[0]["t"]


def test_the_live_storm_answers_from_the_third_model_before_a_hung_request_ends(world, settings_back):
    storm(world, silent=(L1, L2), fast=L3)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {L3}"
    assert [r["who"] for r in world.asked()] == ["home", L1, "home", L2, L3], world.log
    # R7: the main's other key, once, at its copy gap beside L1 (refused in 1 s, it holds nothing below)
    first, second = world.asked("home")
    assert second["key"] != first["key"] and second["t"] - first["t"] == D.MIN_COPY_GAP_S, world.log
    # L2 at L1's late point; L3 once both are silent past twice theirs, not at the 60 s copy window
    assert at(world, L2) - at(world, L1) == D.COLD_LATE_S
    assert at(world, L3) - at(world, L2) == D.STALL_LATE_X * D.COLD_LATE_S
    assert at(world, L3) < D.COPY_WINDOW_S
    assert most_open(world) == D.MAX_LEGS


def test_a_cap_the_user_lowered_still_holds_the_stall_leg(world, settings_back):
    K.set_hedge_max_legs(2)
    storm(world, silent=(L1, L2), fast=L3)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {L1}"        # the hung request's own answer, at 121 s
    assert not world.asked(L3) and most_open(world) == 2, world.log


def test_a_reply_whose_every_request_hangs_asks_on_until_a_model_answers(world, settings_back):
    """decisions/0008: with one stall leg per reply, L4 waited for a hung request to end (here 121 s; 79 s on the
    live A/B of 2026-12-06). Now the next stall leg leaves once the newest is silent past twice its late point."""
    storm(world, silent=(L1, L2, L3), fast=L4)
    result, _ctx, _ = reply(world)
    assert result[0] == f"answer from {L4}"
    assert [r["who"] for r in world.asked()] == ["home", L1, "home", L2, L3, L4], world.log
    assert at(world, L4) - at(world, L3) == D.STALL_LATE_X * D.COLD_LATE_S
    assert most_open(world) == D.MAX_LEGS + 1                   # stall legs go past the core's three-request cap
