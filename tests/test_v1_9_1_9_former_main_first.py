"""1.9.1.9 in Agent Zero (owner points 420, 421): whatever is picked in the chat, the settings' main is its first fallback, and
a refusal "per minute" that comes back in six hours is no minute's. Hermes: ``hermes/tests/test_1_9_1_9_former_main_first.py``."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from test_v1_8_2_7_speed_fallback import Refusal, clean  # noqa: F401  (stubs Agent Zero)
from test_v1_9_0_7_decide_wiring import NEXT, vt, world as plain_world  # noqa: F401  (fixtures, by name)
from test_v1_9_1_5_walk_fan import THE_RULE, reply, world  # noqa: F401
import kame_decide as D
import kame_engine as K

NOT_FREE = ("Rate limit exceeded for model gemini-4-neon (limit: 0 input tokens per minute on Free Tier). Please upgrade your "
            "tier at https://aistudio.google.com/rate-limit.")
MAIN = {"provider": "google", "name": "gemini-4-hydrogen", "api_base": "", "label": "google/gemini-4-hydrogen",
        "identity": "google:gemini-4-hydrogen"}
LIST = {"provider": "google", "name": "gemini-3.8-flash", "api_base": "", "label": "google/gemini-3.8-flash",
        "identity": "google:gemini-3.8-flash"}


def refused(wait, text=NOT_FREE):
    """A 429 "per minute" whose ``retry-after`` header is ``wait`` (his refusals.jsonl, 2026-12-29 22:32: 23230)."""
    exc = Refusal(f"litellm.RateLimitError: {text}", 429)
    if wait is not None:
        exc.response = SimpleNamespace(status_code=429, headers={"retry-after": str(wait)}, text="")
    return exc


@pytest.mark.parametrize("wait, kind", [(23230, D.DAY_SPENT), (3600, D.DAY_SPENT), (600, D.MINUTE_SPENT), (39, D.MINUTE_SPENT),
                                        (None, D.MINUTE_SPENT)])
def test_a_minute_never_lasts_an_hour(wait, kind):
    got, retry, _named = K._kame_kind(refused(wait), "google:gemini-4-neon")
    assert got == kind
    if wait:
        assert retry == pytest.approx(wait)


def test_the_next_model_is_asked_at_once_not_after_fourteen_keys(world, monkeypatch):  # noqa: F811
    monkeypatch.setattr(D, "_race_leg", THE_RULE)
    K.set_fallback_models(NEXT)
    world.plan["home"] = lambda key, n: (lambda: refused(23230), 0.5)
    result, _ctx, _lines = reply(world)
    assert result[0] == f"answer from {NEXT}", result
    asked = world.asked("home")
    assert len(asked) <= D.DAY_WALK_KEYS + 1, "never the fourteen keys of a model the free tier does not have"
    assert world.asked(NEXT)[0]["t"] <= asked[0]["end"] + 0.1, "the next model is asked as soon as the first key says it"


@pytest.mark.parametrize("picked", ["codex_oauth:gpt-5.5", "anthropic:claude-sonnet-5-6", "google:gemini-4-neon"])
def test_the_main_follows_whatever_the_chat_is_on(picked):
    ctx = {"identity": picked, "main_chat": True, "lane_list": [LIST], "main_entry": MAIN}
    assert K._kame_ladder(ctx) == [picked, MAIN["identity"], LIST["identity"]]


@pytest.mark.parametrize("picked", ["codex_oauth:gpt-5.5", "anthropic:claude-sonnet-5-6", "google:gemini-4-neon"])
def test_the_menu_says_the_same(monkeypatch, picked):
    monkeypatch.setattr(K, "_kame_chat_models", lambda context_id: ({"identity": picked}, MAIN))
    monkeypatch.setattr(K, "_kame_context_preset", lambda context_id: "")
    monkeypatch.setattr(K, "lane_lists", lambda preset: {K.LANE_MAIN: [LIST], K.LANE_UTILITY: []})
    rows, _chat = K._kame_view_rows("c")
    assert [(role, e["identity"]) for role, e in rows] == [("primary", picked), ("main", MAIN["identity"]), ("fallback", LIST["identity"])]
