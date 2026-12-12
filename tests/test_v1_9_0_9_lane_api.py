"""1.9.0.9 (decisions/0009): the Fallback tab saves one list per lane, per preset, and the per-model "no fallback".

``kame_fallback_set`` takes ``lane`` (main | utility), an optional ``preset`` (an Agent Zero model preset: its own
list, kept in ``preset_lists``), ``op: use_plain`` (the preset uses the plain list again) and ``op: no_fallback``.
What it saves is what the engine walks after activation (``lane_lists``). Names only, never a key.
"""
from __future__ import annotations

import json

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; also stubs Agent Zero)
import kame_api_stub as stub
import kame_engine as K
import kame_settings as S

API = stub.load_api("kame_fallback_set", K, S)
ROW = [{"provider": "google", "name": "gemini-2.5-flash-lite"}, {"provider": "openai", "name": "gpt-calm"}]


@pytest.fixture(autouse=True)
def fresh():
    stub.reset()
    yield
    stub.reset()
    K.set_utility_fallback_models("")
    K.set_preset_lists("")
    K.set_no_fallback_models("")


def call(body):
    return stub.call(API.KameFallbackSet, body)


def test_the_utility_list_is_saved_apart_from_the_chats():
    stub.CONFIG["fallback_models"] = "google/gemini-3.5-flash"
    out = call({"rows": ROW, "lane": "utility"})
    assert out["ok"], out
    assert stub.CONFIG["fallback_models"] == "google/gemini-3.5-flash", "the chat's list is untouched"
    assert stub.CONFIG["utility_fallback_models"].splitlines() == ["google/gemini-2.5-flash-lite", "openai/gpt-calm"]


def test_a_presets_own_list_is_kept_for_that_preset_and_the_plain_list_stays():
    stub.CONFIG["fallback_models"] = "google/gemini-3.5-flash"
    out = call({"rows": ROW[:1], "lane": "main", "preset": "Cheap"})
    assert out["ok"] and out["preset"] == "Cheap", out
    assert stub.CONFIG["fallback_models"] == "google/gemini-3.5-flash"
    saved = json.loads(stub.CONFIG["preset_lists"])
    assert saved == {"Cheap": {"main": "google/gemini-2.5-flash-lite"}}
    K.set_preset_lists(stub.CONFIG["preset_lists"])
    assert [e["identity"] for e in K.lane_lists("cheap")["main"]] == ["google:gemini-2.5-flash-lite"]
    out = call({"lane": "main", "preset": "cheap", "op": "use_plain"})
    assert out["ok"] and stub.CONFIG["preset_lists"] == "", "the same preset, matched without case"


def test_the_no_fallback_switch_adds_and_removes_one_model():
    out = call({"op": "no_fallback", "model": "google/gemini-3.5-flash", "on": True})
    assert out["ok"] and stub.CONFIG["no_fallback_models"] == "google:gemini-3.5-flash"
    out = call({"op": "no_fallback", "model": "google/gemini-3.5-flash", "on": False})
    assert out["ok"] and stub.CONFIG["no_fallback_models"] == ""
    assert not call({"op": "no_fallback", "model": "", "on": True})["ok"]


def test_an_unknown_lane_saves_nothing():
    out = call({"rows": ROW, "lane": "embedding"})
    assert not out["ok"] and "utility_fallback_models" not in stub.CONFIG


def test_the_lanes_view_names_each_lanes_list_and_switches():
    K.set_fallback_models("google/gemini-3.5-flash")
    K.set_utility_fallback_models("google/gemini-2.5-flash-lite")
    K.set_no_fallback_models("google/gemini-3.5-flash")
    view = K.lanes_view(None)
    assert [r["identity"] for r in view["main"]] == ["google:gemini-3.5-flash"]
    assert view["main"][0]["no_fallback"] is True
    assert [r["identity"] for r in view["utility"]] == ["google:gemini-2.5-flash-lite"]
    assert view["utility_fallback"] is True and view["no_fallback"] == ["google:gemini-3.5-flash"]
    assert "api_key" not in json.dumps(view)
