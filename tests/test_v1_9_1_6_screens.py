"""1.9.1.6 (owner points 278 to 280, 2026-12-24): what each screen shows first, how much room it takes, a fallback switch
that says the truth, and a page that fits a phone. The same design as Hermes' (tests/test_1_9_1_6_screens.py there).

Until 1.9.1.5 the switch read only the lane's own setting: with Fallback on Never, or "Ignore my fallback list" on, it
showed ON while every reply stayed on model 0."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from test_v1_8_2_9_page_store import loaded, run_store, fresh  # noqa: E402,F401  (loads Agent Zero's stubs)
from test_v1_8_2_9_view_logic import run_js

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")
MENU = (ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html").read_text(encoding="utf-8")
SETTINGS_SET, FALLBACK_SET = (f"/plugins/api_rotation_by_kame/{n}" for n in ("kame_settings_set", "kame_fallback_set"))
HEAD = "gemini:gemini-3.8-flash"
IGNORE = [SETTINGS_SET, {"name": "never_fall_back_to_another_model", "value": "false"}]
AUTO = [SETTINGS_SET, {"name": "model_switch", "value": "auto"}]
MODEL_ON = [FALLBACK_SET, {"op": "no_fallback", "model": HEAD, "on": False}]
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
pytestmark = needs_node


def view(state="on", no_fallback=(), main_switch="auto", utility=True):
    return {"fallback": {"state": state, "entries": []},
            "lanes": {"main": [], "utility": [], "no_fallback": list(no_fallback), "main_switch": main_switch, "utility_fallback": utility}}


SWITCH = ("const calls = []; const call = async (path, body) => { calls.push([path, body]); return { ok: path !== data.refuse }; };"
          "const shown = V.laneSwitch(data.view, data.lane, data.head).on;"
          "const res = await V.setLaneSwitch(call, data.view, data.lane, data.head, data.on); return [shown, calls, res && res.ok];")


def switch(view_, lane="main", on=True, refuse=""):
    return run_js(SWITCH, {"view": view_, "lane": lane, "head": HEAD, "on": on, "refuse": refuse})


@pytest.mark.parametrize("held, writes", [
    (view(no_fallback=[HEAD]), [MODEL_ON]),
    (view("off_by_flag"), [IGNORE]),
    (view("off_by_zero", main_switch="never"), [AUTO]),
    (view("no_chain", main_switch="never"), [AUTO]),
    (view("off_by_flag", [HEAD], "never"), [IGNORE, AUTO, MODEL_ON]),
], ids=["its own switch", "ignore my list", "never", "never with an empty list", "all at once"])
def test_the_main_switch_shows_off_and_turning_it_on_undoes_whatever_held_the_list(held, writes):
    assert switch(held) == [False, writes, True]


def test_the_utility_switch_is_not_held_by_the_main_models_setting():
    assert switch(view("off_by_zero", main_switch="never"), "utility")[0] is True
    shown, writes, _ok = switch(view("off_by_flag", utility=False), "utility")
    assert not shown and writes == [IGNORE, [SETTINGS_SET, {"name": "utility_fallback", "value": "on"}]]


def test_turning_it_off_writes_only_the_lanes_own_switch():
    assert switch(view(), on=False) == [True, [[FALLBACK_SET, {"op": "no_fallback", "model": HEAD, "on": True}]], True]
    assert switch(view(), "utility", False)[1] == [[SETTINGS_SET, {"name": "utility_fallback", "value": "off"}]]


def test_a_refusal_stops_the_steps_and_is_what_the_person_is_told():
    assert switch(view("off_by_flag", [HEAD]), refuse=SETTINGS_SET) == [False, [IGNORE], False]


def test_the_folded_line_names_the_preset_in_use_or_counts_them():
    out = run_js("return data.map(V.presetNow);", [[{"name": "Daily", "state": "in use"}, {"name": "B", "state": ""}],
                                                    [{"name": "Daily", "state": "changed"}], [{"name": "A"}, {"name": "B"}], [], None])
    assert out == ["Daily", "Daily · changed", "2 saved", "", ""]


def test_the_menus_presets_fold_at_each_opening_and_lead_to_creating_one():
    out = run_store("const { store: chip } = await import('/plugins/api_rotation_by_kame/webui/kame-rotation-store.js');"
                    "chip.refresh = async () => {}; chip.presetsOpen = true; chip.toggle(); const first = chip.presetsOpen;"
                    "chip.createPreset(); return [first, globalThis.__kameNewPreset === true];", {})
    assert out == [False, True]
    block = MENU[MENU.index('class="kame-rot-fold"'):MENU.index("+ Create a preset")]
    assert 'x-show="$store.kameRotation.presetsOpen"' in block, "the list is drawn only when clicked"
    assert 'x-text="p.presetNow"' in block
    assert 'id="kameNewPreset"' in PAGE


def test_the_fallback_tab_shows_the_list_then_the_presets_then_the_fine_settings():
    at = [PAGE.index('kame-card-title">Fallback models<'), PAGE.index('kame-card-title">Fallback presets<'), PAGE.index("$store.kamePanel.fallbackCards")]
    assert at == sorted(at)


def test_the_settings_tab_puts_the_settings_before_what_clears_or_resets():
    cards = PAGE.index('x-for="card in $store.kamePanel.settingsTabCards"')
    assert PAGE.index(">Refresh<") < cards < PAGE.index('kame-card-title">Maintenance<') < PAGE.index(">Clear pool<")


def second_line(first, second):
    pools = [{"identity": f"gemini:{model}", "keys": len(codes), "healthy": codes.count("r"), "soonest_s": None,
              "key_states": [[f"key:{i:06}", code, None, ""] for i, code in enumerate(codes)]}
             for model, codes in (("gemini-3.8-flash", first), ("gemini-3.7-flash", second))]
    view_ = {"active": True, "generated_at": 1766600000, "pools": pools,
             "fallback": {"state": "on", "entries": [{"identity": p["identity"], "role": "fallback" if i else "primary"} for i, p in enumerate(pools)]}}
    return run_js("return V.nowSentences(data, data.generated_at * 1000).line2;", view_)


def test_keys_of_two_models_are_never_added_up():
    """A quota belongs to a key on one model: "13 keys are out" was said of 14 keys with 9 ready."""
    assert second_line("rdd", "rrr") == "2 of 3 keys of gemini-3.8-flash are out of quota for today — the others carry on."
    assert second_line("rdd", "rdd") == "Some keys of 2 models are out of quota for today — the others carry on."
    assert second_line("rrr", "rrr") == "Nothing wrong."


def test_on_a_phone_the_page_fits_the_screen():
    css = PAGE[PAGE.index("@media (max-width: 640px)"):]
    for rule in (r"\.kame-fb-row \{ flex-wrap: wrap", r"\.kame-setting \{ grid-template-columns: minmax\(0, 1fr\)", r"\.kame-choices \{ flex-wrap: wrap",
                 r"\.kame-rings \{ display: grid; grid-template-columns: repeat\(3", r"\.kame-table \{ display: block; overflow-x: auto"):
        assert re.search(rule, css), rule


def test_an_overload_is_one_short_word_on_a_models_row_and_the_sentence_its_tooltip():
    """1.9.1.3 to today the whole sentence made each row of the list three lines high."""
    data = loaded(fallback_models="google/gemini-3.7-flash")
    for body in data.values():
        for entry in body["view"]["fallback"]["entries"]:
            entry["marked"] = True
    out = run_store("await store.refresh(); return store.rowKeys('gemini:gemini-3.5-flash');", data)
    assert out == {"text": "overloaded earlier", "tone": "warn", "title": "overloaded earlier \u00b7 asked again before it is used"}
    assert PAGE.count("rowKeys(row.provider + ':' + row.name).title") == 1 and PAGE.count("rowKeys(head).title") == 1


def test_one_key_is_a_key_and_two_are_keys():
    """Seen in the pictures for the public pages, 2026-12-24: a person with one key read "1 keys ready"."""
    for codes, text in (("r", "1 key ready"), ("rr", "2 keys ready"), ("rd", "1 of 2 ready")):
        data = loaded()
        for body in data.values():
            view = body["view"]
            pool = dict(view["pools"][0], keys=len(codes), healthy=codes.count("r"), soonest_s=None,
                        key_states=[[f"key:{i:06}", code, None, ""] for i, code in enumerate(codes)])
            view["pools"] = [pool]
            name = pool["identity"]
        assert run_store(f"await store.refresh(); return store.rowKeys({name!r}).text;", data) == text


def test_from_agent_zeros_own_menu_the_small_menu_takes_the_phones_width():
    assert ".kame-rot-popover.overflow-panel { width: min(23rem, calc(100vw - 1rem)) !important; }" in MENU


def test_a_link_far_down_the_page_opens_the_other_tab_from_its_top():
    assert "$watch('$store.kamePanel.tab', () => $nextTick(() => $el.scrollIntoView({ block: 'nearest' })))" in PAGE
