"""1.9.1.6 (owner points 275 and 276, 2026-12-24): KAME's own fallback presets, on its page and in the chip's menu.

"Deve ser apenas presets de fallbacks": the presets Agent Zero already offers in its chat are not listed by KAME. A
fallback preset is the main model (0) with its fallbacks in order (and the utility model's list), kept in KAME's own
data folder; using it sets all of it, or only the fallbacks; it can be updated, renamed and deleted where it is seen.
This replaces 1.9.1.1's design (test_v1_9_1_1_presets.py, removed: it wrote into Agent Zero's own presets)."""
from __future__ import annotations

import json
import shutil
import sys
import types
from pathlib import Path

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; also stubs Agent Zero)
from test_v1_8_2_9_page_store import run_store
import kame_api_stub as stub
import kame_engine as K
import kame_presets as P
import kame_settings as S

ROOT = Path(__file__).resolve().parents[1]
API = stub.load_api("kame_fallback_set", K, S)
sys.modules[f"{stub.PACKAGE}.kame_presets"] = P
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
FALLBACK_SET = "/plugins/api_rotation_by_kame/kame_fallback_set"
CONFIG_GET, CONFIG_SET, OVERRIDE = (f"/plugins/_model_config/{n}" for n in ("model_config_get", "model_config_set", "model_override"))
SLOT = {"provider": "google", "name": "gemini-3.8-flash", "api_base": "", "ctx_length": 200000, "vision": True,
        "api_key": "never-kept", "kwargs": {"extra_headers": {"Authorization": "never-kept"}}}


@pytest.fixture(autouse=True)
def a0(clean, tmp_path, monkeypatch):
    """KAME's data folder is a temporary one, and Agent Zero's model settings are ``a0.slot``."""
    monkeypatch.setenv("KAME_DATA_DIR", str(tmp_path))
    host = types.SimpleNamespace(slot=dict(SLOT), folder=tmp_path)
    mc = types.ModuleType("plugins._model_config.helpers.model_config")
    mc.get_chat_model_config = lambda agent=None: dict(host.slot)
    for name in ("plugins", "plugins._model_config", "plugins._model_config.helpers"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, mc.__name__, mc)
    monkeypatch.setattr(sys.modules["plugins._model_config.helpers"], "model_config", mc, raising=False)
    stub.reset()
    lists("google/gemini-3.7-flash\ngoogle/gemini-3.6-flash", "google/gemini-3.1-flash-lite")
    yield host
    stub.reset()
    lists("", "")
    K.set_preset_lists("")


def lists(main, utility):
    """The lists as saved in the settings and as the engine walks them after activation."""
    stub.CONFIG.update(fallback_models=main, utility_fallback_models=utility)
    K.set_fallback_models(main)
    K.set_utility_fallback_models(utility)


def call(op, **body):
    out = stub.call(API.KameFallbackSet, {"op": op, **body})
    lists(stub.CONFIG.get("fallback_models", ""), stub.CONFIG.get("utility_fallback_models", ""))
    return out


def shown():
    return {p["name"]: p for p in K.lanes_view(None)["fallback_presets"]}


def test_a_saved_preset_shows_its_models_in_order_and_is_in_use(a0):
    assert K.lanes_view(None)["fallback_presets"] == [], "nothing of Agent Zero's own is ever listed"
    out = call("save_preset", name=" Daily ")
    assert out["ok"], out
    daily = shown()["Daily"]
    assert daily["line"] == "0 gemini-3.8-flash → 1 gemini-3.7-flash → 2 gemini-3.6-flash · utility: 1 fallback"
    assert daily["state"] == "in use"


def test_only_names_and_plain_numbers_are_kept_never_a_key(a0):
    call("save_preset", name="Daily")
    text = (a0.folder / "fallback-presets.json").read_text(encoding="utf-8")
    assert "never-kept" not in text and "kwargs" not in text and "api_key" not in text
    assert json.loads(text)["presets"]["Daily"]["model"] == {"provider": "google", "name": "gemini-3.8-flash", "api_base": "",
                                                             "ctx_length": 200000, "vision": True}


def test_it_says_when_the_chat_changed_the_model_or_a_list_was_edited(a0):
    call("save_preset", name="Daily")
    a0.slot["name"] = "gemini-3.5-flash"
    assert shown()["Daily"]["state"] == "fallbacks in use", "Agent Zero's chat changed only the main model"
    lists("google/gemini-3.6-flash", "google/gemini-3.1-flash-lite")
    assert shown()["Daily"]["state"] == "changed"


def test_using_a_preset_puts_both_lists_back(a0):
    call("save_preset", name="Daily")
    lists("google/gemini-2.5-flash", "")
    call("save_preset", name="Light")
    assert [shown()[n]["state"] for n in ("Daily", "Light")] == ["", "in use"]
    out = call("use_preset", name="daily")
    assert out == {"ok": True, "message": "“Daily” is in use"}
    assert stub.CONFIG["fallback_models"].split() == ["google/gemini-3.7-flash", "google/gemini-3.6-flash"]
    assert stub.CONFIG["utility_fallback_models"] == "google/gemini-3.1-flash-lite"
    assert [shown()[n]["state"] for n in ("Daily", "Light")] == ["in use", ""]


def test_what_it_says_when_the_main_model_stayed(a0):
    call("save_preset", name="Daily")
    a0.slot["name"] = "gemini-3.5-flash"
    assert "your main model stays" in call("use_preset", name="Daily", lists_only=True)["message"]
    assert "this chat kept its main model" in call("use_preset", name="Daily")["message"], "never said to be whole when it is not"


def test_a_list_tied_to_the_chats_agent_zero_preset_is_written_there(a0, monkeypatch):
    """Issue #6: whoever gave an Agent Zero preset its own list keeps it, and a fallback preset fills the list in force."""
    call("save_preset", name="Daily")
    tied = json.dumps({"Fast": {"main": "google/gemini-2.5-flash"}})
    stub.CONFIG["preset_lists"] = tied
    K.set_preset_lists(tied)
    monkeypatch.setattr(K, "_kame_context_agent", lambda context_id: object() if context_id else None)
    monkeypatch.setattr(K, "_kame_effective_preset", lambda agent=None: "Fast")
    assert call("use_preset", name="Daily", context_id="c1")["ok"]
    own = json.loads(stub.CONFIG["preset_lists"])["Fast"]
    assert own["main"].split() == ["google/gemini-3.7-flash", "google/gemini-3.6-flash"]
    assert "utility" not in own, "the list that was not tied stays the plain one"


def test_rename_and_delete(a0):
    call("save_preset", name="Daily")
    call("save_preset", name="Light")
    assert not call("rename_preset", name="Daily", to="light")["ok"], "never over another preset"
    assert not call("rename_preset", name="Daily", to="  ")["ok"]
    assert call("rename_preset", name="Light", to="Fast")["ok"]
    assert list(shown()) == ["Daily", "Fast"] and shown()["Fast"]["state"] == "in use"
    assert call("rename_preset", name="Daily", to="daily")["ok"], "only its capitals"
    before = dict(stub.CONFIG)
    assert call("delete_preset", name="Fast")["ok"] and list(shown()) == ["daily"]
    assert not call("delete_preset", name="Fast")["ok"] and not call("use_preset", name="Fast")["ok"]
    assert stub.CONFIG == before, "deleting a preset changes no model and no list"


def test_two_saves_in_the_same_instant_show_the_last_one(a0, monkeypatch):
    """1.9.1.9: Windows can give two writes less than about 15 ms apart the same time; with the same size too, the old
    names stayed on the screen (seen on GitHub's Windows, 2026-12-29)."""
    real = Path.stat

    class SameInstant:
        def __init__(self, info):
            self.st_mtime_ns, self.st_size, self.st_mode = 1, info.st_size, info.st_mode

    monkeypatch.setattr(Path, "stat", lambda self, **kw: SameInstant(real(self, **kw)) if self == P._path() else real(self, **kw))
    call("save_preset", name="Daily")
    assert list(shown()) == ["Daily"]
    assert call("rename_preset", name="Daily", to="daily")["ok"] and list(shown()) == ["daily"]


def test_a_save_over_a_name_keeps_one_preset(a0):
    call("save_preset", name="Daily")
    lists("google/gemini-2.5-flash", "")
    call("save_preset", name="DAILY")
    assert list(shown()) == ["Daily"] and "gemini-2.5-flash" in shown()["Daily"]["line"]
    assert not call("save_preset", name="  ")["ok"]


def test_a_file_that_cannot_be_read_is_never_written_over(a0):
    path = a0.folder / "fallback-presets.json"
    path.write_text('{"presets": {"Daily"', encoding="utf-8")
    assert shown() == {}, "the page still opens"
    assert not call("save_preset", name="New")["ok"]
    assert path.read_text(encoding="utf-8") == '{"presets": {"Daily"'


def test_the_view_survives_a_missing_module(a0, monkeypatch):
    monkeypatch.setattr(K, "_KPRE", None)
    assert K.lanes_view(None)["fallback_presets"] == []


# -- the page and the menu -------------------------------------------------------------------------------------------

PRESET = {"name": "Local", "state": "", "main_on": False, "line": "0 qwen → 1 b", "ids": [],
          "model": {"provider": "openai", "name": "qwen", "api_base": "http://127.0.0.1:8000/v1", "ctx_length": 32000}}
CONFIG = {"chat_model": {**SLOT, "api_base": "https://old"}, "utility_model": {"provider": "google", "name": "u"}}
OK = {FALLBACK_SET: {"ok": True, "message": "done"}, CONFIG_GET: {"config": CONFIG}, CONFIG_SET: {"ok": True},
      OVERRIDE: {"override": {"preset_name": "Fast"}}}
VIEW = "store.refresh = async () => {}; store.data = { view: { lanes: " + json.dumps(
    {"preset": "", "presets": ["Default", "Balance"], "main": [], "utility": [], "plain": {"main": [], "utility": []},
     "preset_lists": {},
     "fallback_presets": [PRESET, {**PRESET, "name": "Daily", "state": "in use", "main_on": True}]}) + " } };"
CHAT = "globalThis.Alpine = { store: () => ({ selected: 'c1' }) };"


@needs_node
def test_use_sets_the_main_model_first_then_the_lists():
    calls = run_store(CHAT + VIEW + "await store.usePreset(store.fallbackPresets[0]); return calls;", OK)
    assert [c[0].rsplit("/", 1)[1] for c in calls] == ["model_config_get", "model_config_set", "model_override", "model_override",
                                                       "kame_fallback_set"]
    sent = calls[1][1]["config"]
    assert sent["chat_model"] == {**CONFIG["chat_model"], **PRESET["model"]}, "its endpoint and context size come with it"
    assert sent["utility_model"] == CONFIG["utility_model"]
    assert calls[3][1] == {"context_id": "c1", "action": "clear"}, "the chat had picked another model: it follows the setting again"
    assert calls[4][1] == {"op": "use_preset", "name": "Local", "context_id": "c1", "lists_only": False}


@needs_node
def test_agent_zeros_own_model_name_is_read_again_after_the_main_model_changed():
    """Seen live (2026-12-24): the button beside the message box kept the old model's name."""
    named = ("const read = []; globalThis.Alpine = { store: (n) => n === 'modelConfig'"
             " ? { refreshSwitcher: async (c) => { read.push(c); throw new Error('gone'); } } : { selected: 'c1' } };")
    out = run_store(named + VIEW + "await store.usePreset(store.fallbackPresets[0], true); const lists = read.length;"
                    "await store.usePreset(store.fallbackPresets[0]); return [lists, read, store.presetNote];", OK)
    assert out == [0, ["c1"], "done"], "only when the model changed, and its failure stops nothing"


@needs_node
def test_fallbacks_only_and_a_preset_whose_main_model_is_in_use_touch_no_model():
    calls = run_store(VIEW + "await store.usePreset(store.fallbackPresets[0], true); await store.usePreset(store.fallbackPresets[1]); return calls;", OK)
    assert [c[1]["lists_only"] for c in calls] == [True, False] and {c[0] for c in calls} == {FALLBACK_SET}


@needs_node
def test_a_main_model_that_was_not_saved_moves_no_list():
    out = run_store(VIEW + "await store.usePreset(store.fallbackPresets[0]); return [calls.length, store.presetNote];",
                    {**OK, CONFIG_SET: {"ok": False, "error": "refused"}})
    assert out == [2, "not saved (refused)"]


@needs_node
def test_saving_keeps_what_is_on_screen():
    out = run_store(VIEW + "store.rowsDirty = true; store.rows = [{ provider: 'google', name: 'm', api_base: '' }];"
                    "store.presetName = 'New'; const label = store.presetSaveLabel; await store.savePreset(store.presetName);"
                    "return [calls.map((c) => c[1].op || 'list'), store.presetName, label];",
                    {FALLBACK_SET: {"ok": True, "entries": [{"provider": "google", "name": "m"}], "message": "saved"}})
    assert out == [["list", "save_preset"], "", "Save as preset"]
    out = run_store(VIEW + "store.rowsDirty = true; store.rows = [{ provider: 'google', name: '', api_base: '' }];"
                    "await store.savePreset('New'); return [calls.map((c) => c[1].op || 'list'), store.presetNote];",
                    {FALLBACK_SET: {"ok": True, "entries": [], "message": "saved"}})
    assert out[0] == ["list"] and "Finish the list" in out[1], "a row with no model is not saved behind the person's back"
    out = run_store(VIEW + "store.headDirty = true; await store.savePreset('New'); return [calls.length, store.presetNote];", OK)
    assert out[0] == 0 and "model 0" in out[1]


@needs_node
def test_the_save_button_says_when_it_replaces():
    # owner point 279: the card sits right under the list it saves, so the list is not written out a second time
    out = run_store(VIEW + "const a = store.presetSaveLabel; store.presetName = 'local'; return [a, store.presetSaveLabel];", {})
    assert out == ["Save as preset", "Replace “Local”"]


@needs_node
def test_rename_and_delete_from_the_row():
    out = run_store(VIEW + "store.presetEdit = { kind: 'rename', name: 'Local', text: ' Home ' }; await store.renamePreset();"
                    "const closed = store.presetEdit; await store.deletePreset('Home'); return [calls.map((c) => c[1]), closed];", OK)
    assert out == [[{"op": "rename_preset", "name": "Local", "to": "Home"}, {"op": "delete_preset", "name": "Home"}], None]


@needs_node
def test_a_refused_rename_stays_open():
    out = run_store(VIEW + "store.presetEdit = { kind: 'rename', name: 'Local', text: 'Daily' }; await store.renamePreset();"
                    "return [store.presetEdit.text, store.presetNote];", {FALLBACK_SET: {"ok": False, "message": "another preset is named “Daily”"}})
    assert out == ["Daily", "another preset is named “Daily”"]


@needs_node
def test_agent_zeros_own_presets_show_only_for_who_ties_a_list_to_one():
    out = run_store(VIEW + "const a = store.tiedLists; store.tiedOpen = true; const b = store.tiedLists; store.tiedOpen = false;"
                    "store.data.view.lanes.preset_lists = { Fast: { main: [] } }; return [a, b, store.tiedLists];", {})
    assert out == [False, True, True]


def test_the_page_and_the_menu_draw_the_same_rows():
    page = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")
    menu = (ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html").read_text(encoding="utf-8")
    assert "$store.kamePanel.fallbackPresets" in page and "p.fallbackPresets" in menu
    for text in (page, menu):
        assert "Fallback presets" in text and ">Use</button>" in text and ">Fallbacks only</button>" in text
    for word in ("Update", "Rename", "Delete", "Yes, delete", "Keep it"):
        assert word in page, word
    store = (ROOT / "webui" / "kame-panel-store.js").read_text(encoding="utf-8")
    assert "model_presets" not in store + page + menu, "Agent Zero's own presets are never read or written by the page"
    settings = (ROOT / "kame_settings.py").read_text(encoding="utf-8")
    config = (ROOT / "webui" / "config.html").read_text(encoding="utf-8")
    for text in (page, config, settings):
        assert "Every reply starts on" not in text, "not true since 1.9.1.3"
