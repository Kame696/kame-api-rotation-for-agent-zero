"""1.8.3.0 (A4) - the Fallback models tab carries Hermes' shelf "If your model cannot answer".

Fallback is not a number of seconds, it is a choice: Automatic / Set time / Never, the seconds only under
"Set time" (Hermes' Settings tab, and Agent Zero's since 1.8.2.8). The Fallback models tab used to keep a
second, contradicting field "Switch to the next model after (seconds)". Now the tab shows the SAME shelf,
drawn by the same markup from the same data, above the list editor (1.9.1.6, owner point 279: the list and its
presets come first, the settings after them). The page logic runs in node against the
real status report (`tests/js/hooks.mjs`); the markup is checked in the file.
"""
from __future__ import annotations

from pathlib import Path

from test_v1_8_2_9_page_store import run_store, loaded  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
WEBUI = ROOT / "webui"
PANEL = (WEBUI / "kame-panel.html").read_text(encoding="utf-8")


def card_block(loop_source):
    """The markup of the shelf loop that iterates ``loop_source``, up to its closing template."""
    head = f'<template x-for="card in {loop_source}" :key="card.id">'
    assert PANEL.count(head) == 1, loop_source
    start = PANEL.index(head)
    end = PANEL.index("\n        </template>", start)
    return PANEL[start + len(head):end]


# -- the markup -----------------------------------------------------------------------------------

def test_the_old_seconds_field_is_gone_from_every_file_of_the_page():
    for path in list(WEBUI.glob("*")) + list((ROOT / "extensions").rglob("*")):
        if path.suffix in {".html", ".js", ".css"}:
            assert "Switch to the next model after" not in path.read_text(encoding="utf-8"), path.name
    fallback = PANEL.split("<!-- ===== Fallback models ===== -->", 1)[1].split("<!-- ===== Events", 1)[0]
    assert "failover_after_seconds" not in fallback.replace("fallbackCards", "")


def test_the_fallback_tab_draws_the_shelf_with_the_markup_of_the_settings_tab():
    # Until 1.9.0.8 the Fallback tab copied the Settings tab's markup. 1.9.0.9 (owner points 94, 100, approved mockup
    # audit/2026-12-07-ui-review-mockups/a0.png) draws the same card, from the same data and save path (the data
    # tests below), one line per setting with its long text behind "i", so the list is not pushed down the page.
    settings_markup = card_block("$store.kamePanel.settingsTabCards")
    fallback_markup = card_block("$store.kamePanel.fallbackCards")
    assert '<template x-for="m in card.rows" :key="m.name">' in settings_markup
    assert '<template x-for="m in card.rows" :key="m.name">' in fallback_markup
    for piece in ('class="kame-row1"', 'class="kame-info"', 'x-show="why"', 'x-text="m.sentence"',
                  "'When to change it: ' + m.when", "$store.kamePanel.save(m.name, c)", "$store.kamePanel.reset(m.name)"):
        assert piece in fallback_markup, piece
    fallback = PANEL.split("<!-- ===== Fallback models ===== -->", 1)[1].split("<!-- ===== Events", 1)[0]
    # 1.9.1.6 (owner points 279, 280): what a person comes for comes first - the list, the presets that save it, then
    # the fine settings (they stood above the list from 1.8.3.0 to 1.9.1.5)
    order = [fallback.index(word) for word in ("kame-fb-row", "Fallback presets</div>", "fallbackCards")]
    assert order == sorted(order), order


def test_the_shelf_is_on_the_fallback_tab_only():
    """1.9.1.6 (owner point 280): the Settings tab repeated the shelf and the whole list, with a button to this tab;
    Hermes' has had neither since 1.9.0.9."""
    assert "shows_fallback" not in PANEL and "fallbackList.entries" not in PANEL
    out = run_store("await store.refresh(); return [store.settingsTabCards.map(c => c.id), store.fallbackCards.map(c => c.id)];", loaded())
    assert "extra" not in out[0] and "speed" in out[0] and out[1] == ["extra"]


def test_the_intro_names_the_main_model_rule_and_the_old_wording_is_gone():
    # 1.9.0.7: background jobs walked the main list (H10). 1.9.0.9 (RULES P17, owner 2026-12-07): one lane per role,
    # so a background job never uses the main list; the utility has its own list, compression still stays put.
    # 1.9.0.9's approved mockup moved the long intro into one line under the list switch (laneNote).
    store = (WEBUI / "kame-panel-store.js").read_text(encoding="utf-8")
    note = store.split("get laneNote()", 1)[1].split("\n  },", 1)[0]
    assert "This list never takes your chat's models" in note
    assert "compression stays on its own model" in note
    # 1.9.1.9: the order's sentence is kame-view.js's (`laneOrderText`), which also names the former main (RULES P25)
    assert "laneOrderText(this.view, this.editLane" in note
    order = (ROOT / "webui" / "kame-view.js").read_text(encoding="utf-8").split("export function laneOrderText", 1)[1].split("\n}", 1)[0]
    assert "If 0 cannot answer" in order and "answer in order" in order
    assert "model 0 never moves to another model; it still rotates its own keys" in note
    fallback = PANEL.split("<!-- ===== Fallback models ===== -->", 1)[1].split("<!-- ===== Events", 1)[0]
    assert "Main model" in fallback and "Utility model" in fallback and "$store.kamePanel.laneNote" in fallback
    for old in ("every key resting longer than the time below", "Agent Zero has no fallback list of its own"):
        assert old not in fallback and old not in note


# -- the data -------------------------------------------------------------------------------------

def test_fallback_is_no_row_the_switch_of_the_list_says_it():
    """1.9.1.6 (owner point 281): Automatic / Set time / Never and its seconds left the page; the list has one switch."""
    names = "await store.refresh(); store.showAdvanced = SHOWN; return store.fallbackCards[0].rows.map(r => r.name);"
    for mode in ("auto", "timed", "never"):
        assert run_store(names.replace("SHOWN", "false"), loaded(model_switch=mode)) == ["reply_notice"], mode
        assert not {"model_switch", "failover_after_seconds"} & set(run_store(names.replace("SHOWN", "true"), loaded(model_switch=mode)))


def test_the_advanced_two_follow_the_advanced_rule():
    plain = run_store("await store.refresh(); return store.fallbackCards[0].rows.map(r => r.name);", loaded())
    assert "reply_notice" in plain and "max_total_wait_seconds" not in plain and "never_fall_back_to_another_model" not in plain
    shown = run_store(
        "await store.refresh(); store.showAdvanced = true;"
        "return [store.fallbackCards[0].rows.map(r => r.name), store.settingCards.find(c => c.id === 'extra').rows.map(r => r.name)];",
        loaded())
    assert sorted(shown[0]) == ["max_total_wait_seconds", "never_fall_back_to_another_model", "reply_notice"]
    assert shown[0] == shown[1], "the same rows in the same order as the Settings tab"
    changed = run_store("await store.refresh(); return store.fallbackCards[0].rows.map(r => r.name);",
                        loaded(max_total_wait_seconds=600))
    assert "max_total_wait_seconds" in changed, "a changed setting never hides"


def test_the_two_tabs_share_one_card_and_one_save_path():
    out = run_store(
        "await store.refresh();"
        "const a = store.settingCards.find(c => c.id === 'extra'), b = store.fallbackCards[0];"
        "return { same: JSON.stringify(a) === JSON.stringify(b), count: store.fallbackCards.length,"
        "        extra: store.extraAdvancedCount };", loaded())
    assert out["same"] is True and out["count"] == 1 and out["extra"] == 2


def test_choosing_a_button_saves_the_setting_through_the_settings_endpoint():
    out = run_store(
        "await store.refresh(); await store.save('model_switch', 'timed');"
        "return calls.map(c => c[0]).filter(p => p.includes('settings_set') || p.includes('kame_settings'));",
        {**loaded(), "/plugins/api_rotation_by_kame/kame_settings_set": {"ok": True, "settings": {"model_switch": "timed"}}})
    assert out, "the choice was sent to the host"
