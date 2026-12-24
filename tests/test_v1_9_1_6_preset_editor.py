"""1.9.1.6 (issue #6 of the Agent Zero repository, a user's report of 2026-12-23): the preset editor of the Fallback tab.
Three things it did wrong, each one here as it was told:

- "Give it its own list" had no way back before "Save": the only button that undoes it appeared after saving;
- the page opened on the preset chosen the last time, not on the list in force for the chat on screen;
- a preset just clicked did not look chosen: those rows left the page (owner point 276, 2026-12-24: KAME lists only its
  own fallback presets, test_v1_9_1_6_fallback_presets.py), and the selector says which list is open."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; also stubs Agent Zero)
from test_v1_8_2_9_page_store import run_store

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

HTML = (Path(__file__).resolve().parents[1] / "webui" / "kame-panel.html").read_text(encoding="utf-8")
ROW = lambda name: {"provider": "google", "name": name, "api_base": ""}  # noqa: E731


def setup(preset="Fast", own=None):
    lanes = {"preset": preset, "presets": ["Default", "Fast", "Local"], "main": [], "utility": [],
             "plain": {"main": [ROW("gemini-3.8-flash"), ROW("gemini-3.7-flash")], "utility": []},
             "preset_lists": {"Fast": {"main": [ROW("gemini-3.5-flash")]}} if own is None else own}
    return "store.refresh = async () => {}; store.data = { view: { lanes: " + json.dumps(lanes) + " } };"


def test_a_list_just_started_can_be_dropped_before_it_is_saved(clean):
    out = run_store(setup() + "store.setEditPreset('Local'); store.startOwnList();"
                    "const during = [store.editorOpen, store.ownListStarted, store.rows.length];"
                    "store.cancelOwnList();"
                    "return { during, after: [store.editorOpen, store.ownListStarted, store.rows.length, store.rowsDirty], calls };", {})
    assert out["during"] == [True, True, 2]
    assert out["after"] == [False, False, 0, False], "back to 'uses the default list', nothing unsaved"
    assert out["calls"] == [], "nothing was ever sent"


def test_a_saved_list_has_the_other_button_not_this_one(clean):
    out = run_store(setup() + "store.setEditPreset('Fast'); return [store.presetHasOwn, store.ownListStarted];", {})
    assert out == [True, False]
    assert re.search(r'x-show="\$store\.kamePanel\.ownListStarted"[^<]*>\s*<button[^>]*cancelOwnList\(\)', HTML)


@pytest.mark.parametrize("preset,own,shown", [
    ("Fast", None, "Fast"),                                     # it has a list of its own: that one
    ("fast", None, "Fast"),                                     # by Agent Zero's spelling
    ("Local", None, ""),                                        # it uses the default list: the default list
    ("Default", None, ""),
    ("Default", {"Default": {"utility": []}}, "Default"),       # saved empty is a list of its own too
    ("", None, ""),
])
def test_the_page_opens_on_the_list_in_force_for_the_chat(clean, preset, own, shown):
    out = run_store(setup(preset, own) + "store.prepareSearch = async () => {}; store.editPreset = 'Local';"
                    "await store.onOpen(); store.cleanup(); return store.editPreset;", {})
    assert out == shown


def test_opening_keeps_what_is_not_saved_and_a_choice_made_meanwhile(clean):
    base = setup("Fast") + "store.prepareSearch = async () => {};"
    out = run_store(base + "store.setEditPreset('Local'); store.startOwnList(); await store.onOpen(); store.cleanup();"
                    "return [store.editPreset, store.ownListStarted];", {})
    assert out == ["Local", True]
    out = run_store(base + "store.refresh = async () => { store.setEditPreset('Local'); }; store.editPreset = '';"
                    "await store.onOpen(); store.cleanup(); return store.editPreset;", {})
    assert out == "Local"


def test_a_preset_on_the_default_list_shows_that_list(clean):
    """"Why does it display only one unclickable model instead of the default list?" It also said "no list yet"."""
    code = ("store.setEditPreset('Local'); const read = () => [store.editorOpen, store.defaultListShown.map((m) => m.name), store.rows.length];"
            "const closed = read(), note = store.laneNote; store.startOwnList(); const own = read(); store.setEditPreset('Fast'); return [closed, own, read(), note];")
    lanes_on = "store.isNoFallback = () => false; store.laneHead = () => 'google:gemini-helium';"
    closed, started, own, note = run_store(setup() + lanes_on + code, {})
    assert closed == [False, ["gemini-3.8-flash", "gemini-3.7-flash"], 0]
    assert started == [True, [], 2] and own == [True, [], 1], "never the two lists at once"
    assert "1 \u2192 2 answer in order" in note and "no list yet" not in note
    assert re.search(r'x-for="\(m, i\) in \$store\.kamePanel\.defaultListShown"', HTML)


def test_an_empty_default_list_is_said(clean):
    out = run_store(setup() + "store.data.view.lanes.plain.main = []; store.setEditPreset('Local'); return store.defaultListShown;", {})
    assert out == [] and "The default list is empty" in HTML
