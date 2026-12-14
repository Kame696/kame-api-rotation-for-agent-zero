"""1.9.1.1 (owner point 120; mockup audit/2026-12-13-1.9.1.1-mockups/mockups.png, panel 2): Agent Zero presets in the
Fallback tab. A preset = the main model + its fallback lists (+ the utility model): "Save as new preset" stores the
models in use (Agent Zero's own `model_presets` API, the one its preset manager uses - a preset holds no key) and the
lists on screen (KAME's per-preset lists); Update / Rename / Delete keep Agent Zero's presets and KAME's lists in step;
each preset says what it holds. Agent Zero's API is faked: every call is recorded."""
from __future__ import annotations

import shutil

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; also stubs Agent Zero)
from test_v1_8_2_9_page_store import run_store

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

PRESETS = "/plugins/_model_config/model_presets"
CONFIG_GET = "/plugins/_model_config/model_config_get"
FALLBACK_SET = "/plugins/api_rotation_by_kame/kame_fallback_set"
HTML = None

A0_PRESETS = [
    {"name": "Default", "chat": {"provider": "google", "name": "gemini-4-hydrogen"}, "utility": {"provider": "google", "name": "gemini-3.5-flash-lite"}},
    {"name": "Fast", "chat": {"provider": "google", "name": "gemini-3.6-flash"}},
]
CONFIG = {"chat_model": {"provider": "google", "name": "gemini-4-hydrogen", "ctx_length": 100000},
          "utility_model": {"provider": "google", "name": "gemini-3.5-flash-lite"},
          "embedding_model": {"provider": "huggingface", "name": "all-MiniLM"}}
ROW = lambda name: {"provider": "google", "name": name, "api_base": ""}  # noqa: E731
LANES = {"plain": {"main": [ROW("gemini-3.8-flash"), ROW("gemini-3.7-flash"), ROW("gemini-3.6-flash"), ROW("gemini-3.5-flash")],
                   "utility": []},
         "preset_lists": {"Fast": {"main": [ROW("gemini-3.5-flash"), ROW("gemini-3.8-flash")]}},
         "presets": ["Default", "Fast"], "main": [], "utility": []}
SETUP = ("store.refresh = async () => {}; store.data = { view: { lanes: " + __import__("json").dumps(LANES) + " } };")
ANSWERS = {PRESETS: {"ok": True, "presets": A0_PRESETS}, CONFIG_GET: {"config": CONFIG}, FALLBACK_SET: {"ok": True}}


def calls_to(out, path):
    return [body for p, body in out["calls"] if p == path]


def test_each_preset_says_its_model_and_how_many_fallbacks(clean):
    out = run_store(SETUP + "await store.loadA0Presets(); return store.a0Presets.map(p => store.presetLine(p));", ANSWERS)
    assert out == ["gemini-4-hydrogen → 4 fallbacks · utility gemini-3.5-flash-lite",   # the default list
                   "gemini-3.6-flash → 2 fallbacks"]                                     # its own list


def test_save_as_new_preset_stores_the_models_in_use_and_the_lists_on_screen(clean):
    out = run_store(SETUP + "store.setEditPreset('Fast'); store.presetName = 'Computer use'; await store.saveAsPreset();"
                    "return { calls, note: store.rowsNote, edit: store.editPreset };", ANSWERS)
    saved = [b for b in calls_to(out, PRESETS) if b["action"] == "save"]
    assert len(saved) == 1
    names = [p["name"] for p in saved[0]["presets"]]
    assert names == ["Default", "Fast", "Computer use"], "the others are sent back as Agent Zero gave them"
    new = saved[0]["presets"][-1]
    assert new["chat"] == CONFIG["chat_model"] and new["utility"] == CONFIG["utility_model"]
    assert new["embedding"] == CONFIG["embedding_model"]
    assert "api_key" not in str(saved[0]), "a preset never carries a key"
    lists = calls_to(out, FALLBACK_SET)
    assert lists == [{"rows": LANES["preset_lists"]["Fast"]["main"], "lane": "main", "preset": "Computer use"}]
    assert out["edit"] == "Computer use" and out["note"].startswith('Preset "Computer use" saved')


def test_a_name_in_use_or_empty_is_refused_before_anything_is_written(clean):
    for name in ("", "fast"):
        out = run_store(SETUP + f"store.presetName = {name!r}; await store.saveAsPreset(); return {{ calls, note: store.rowsNote }};",
                        ANSWERS)
        assert not [b for b in calls_to(out, PRESETS) if b["action"] == "save"] and not calls_to(out, FALLBACK_SET)
        assert out["note"]


def test_update_rename_and_delete_keep_agent_zero_and_the_lists_in_step(clean):
    out = run_store(SETUP + "store.setEditPreset('Fast'); await store.loadA0Presets(); await store.updatePreset(); return { calls };", ANSWERS)
    saved = [b for b in calls_to(out, PRESETS) if b["action"] == "save"][0]["presets"]
    assert saved[1]["name"] == "Fast" and saved[1]["chat"] == CONFIG["chat_model"]
    assert saved[0] == A0_PRESETS[0]

    out = run_store(SETUP + "store.setEditPreset('Fast'); await store.loadA0Presets(); store.presetName = 'Quick';"
                    "await store.renamePreset(); return { calls, edit: store.editPreset };", ANSWERS)
    save = [b for b in calls_to(out, PRESETS) if b["action"] == "save"][0]
    assert [p["name"] for p in save["presets"]] == ["Default", "Quick"] and save["renames"] == [{"from": "Fast", "to": "Quick"}]
    assert calls_to(out, FALLBACK_SET) == [{"rows": LANES["preset_lists"]["Fast"]["main"], "lane": "main", "preset": "Quick"},
                                           {"op": "use_plain", "lane": "main", "preset": "Fast"}]
    assert out["edit"] == "Quick"

    out = run_store(SETUP + "store.setEditPreset('Fast'); await store.loadA0Presets(); await store.deletePreset(); return { calls, edit: store.editPreset };", ANSWERS)
    assert [p["name"] for p in [b for b in calls_to(out, PRESETS) if b["action"] == "save"][0]["presets"]] == ["Default"]
    assert calls_to(out, FALLBACK_SET) == [{"op": "use_plain", "lane": "main", "preset": "Fast"}]
    assert out["edit"] == ""


def test_default_is_never_deleted_and_the_page_draws_the_buttons(clean):
    out = run_store(SETUP + "store.setEditPreset('Default'); await store.deletePreset(); return { calls };", ANSWERS)
    assert not [b for b in calls_to(out, PRESETS) if b.get("action") == "save"]
    from pathlib import Path
    html = (Path(__file__).resolve().parent.parent / "webui" / "kame-panel.html").read_text(encoding="utf-8")
    for needle in ("Save as new preset", "saveAsPreset()", "updatePreset()", "renamePreset()", "deletePreset()",
                   "Your presets", "presetLine(p)"):
        assert needle in html, needle
