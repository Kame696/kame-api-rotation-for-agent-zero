"""Issue #6 (dark-penguin, 2026-12-23): a list of fallback models belongs to a preset. It does since 1.9.0.9; this is the
reporter's own setup, saved through the page's API and read back by the engine: a local preset with no fallback at all, a local
main model beside Google utilities, and a preset where both of Google's models are main and utility. No list is switched on or off
between them, and no model has to fall back to itself."""
from __future__ import annotations

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; also stubs Agent Zero)
import kame_api_stub as stub
import kame_engine as K
import kame_settings as S

API = stub.load_api("kame_fallback_set", K, S)
A = {"provider": "google", "name": "gemini-3.5-flash-lite"}
B = {"provider": "google", "name": "gemini-3.1-flash-lite"}


@pytest.fixture(autouse=True)
def fresh():
    stub.reset()
    yield
    stub.reset()
    K.set_fallback_models("")
    K.set_utility_fallback_models("")
    K.set_preset_lists("")


def save(preset, lane, rows):
    out = stub.call(API.KameFallbackSet, {"rows": rows, "lane": lane, "preset": preset})
    assert out["ok"], out


def names(preset, lane):
    return [e["identity"] for e in K.lane_lists(preset)[lane]]


def test_each_preset_of_the_report_keeps_its_own_lists():
    stub.CONFIG["utility_fallback_models"] = "google/gemini-3.1-flash-lite"      # the default list: what most presets want
    save("Local fast", "main", [])
    save("Local fast", "utility", [])
    save("Google", "main", [B])
    K.set_fallback_models(stub.CONFIG.get("fallback_models", ""))
    K.set_utility_fallback_models(stub.CONFIG["utility_fallback_models"])
    K.set_preset_lists(stub.CONFIG["preset_lists"])
    assert names("Local fast", "main") == [] and names("Local fast", "utility") == [], "saved empty: no fallback, not the default"
    assert names("Local slow", "main") == [] and names("Local slow", "utility") == ["google:gemini-3.1-flash-lite"]
    assert names("Google", "main") == ["google:gemini-3.1-flash-lite"], "the main model's next one, itself not listed"
    assert names("Google", "utility") == ["google:gemini-3.1-flash-lite"]


def test_an_empty_list_of_a_preset_wins_over_a_full_default():
    stub.CONFIG["fallback_models"] = "google/gemini-3.5-flash-lite\ngoogle/gemini-3.1-flash-lite"
    save("Local fast", "main", [])
    K.set_fallback_models(stub.CONFIG["fallback_models"])
    K.set_preset_lists(stub.CONFIG["preset_lists"])
    assert names("local FAST", "main") == [] and len(names("Default", "main")) == 2
    assert K.lanes_view(None)["preset_lists"]["local fast"]["main"] == [], "the page shows it as the preset's own list"
