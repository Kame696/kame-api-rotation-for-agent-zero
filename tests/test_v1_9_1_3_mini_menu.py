"""1.9.1.3: the chip's mini menu after the owner's review of 2026-12-14 (owner points 134-138), and the live model.

- No Agent Zero preset and no model search in the menu (point 134): Agent Zero has both, and the model set in its
  chat is model 0. 1.9.1.6 (owner point 276): KAME's own fallback presets are in the menu
  (tests/test_v1_9_1_6_fallback_presets.py); Agent Zero's still are not.
- A small "Events" link beside "Last replies" opens the page on its Events tab (point 136). The two times stay
  (first word / total): the owner kept them on 2026-12-15.
- A row's status is one short word; the whole status is its tooltip (point 137): "overloaded earlier · asked again before
  it is used" took the row's width and left the model's name as "ge…".
- The live ring lights the models the reply really asks (2026-12-15): ``activity.asking``. Before, the model the
  reply started on was lit while it was held busy and another model answered in its place.
"""
from __future__ import annotations

import re
import types
from pathlib import Path

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (loads Agent Zero's stubs first)
from test_v1_8_3_1_chip_popover import NOW, report, run_js  # noqa: F401
import kame_engine as K

ROOT = Path(__file__).resolve().parents[1]
MENU = (ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html").read_text(encoding="utf-8")
STORE = (ROOT / "webui" / "kame-rotation-store.js").read_text(encoding="utf-8")
LANES = {"main": [], "utility": [], "utility_model": "", "no_fallback": [], "presets": ["Default"], "preset": "Default"}


def test_the_menu_has_no_agent_zero_preset_and_no_model_search():
    for gone in ("Agent Zero preset", "lanes.presets", "kame-rot-search", "Search a model", "pickModel", "kame-rot-presetrow"):
        assert gone not in MENU, gone
    for gone in ("model_presets", "pickModel", "model_search", "model_override", "_catalog"):
        assert gone not in STORE, gone
    out = run_js("return V.chipMenu(data, data.view.generated_at * 1000, 'main');", {**report(lanes=LANES)})
    assert "preset" not in out and "presets" not in out


def test_the_fallback_switch_stays_in_the_menu():
    assert 'role="switch"' in MENU and "setLaneFallback(!p.fallbackOn)" in MENU


def test_an_events_link_beside_last_replies_opens_the_events_tab():
    cap = MENU[MENU.index('class="kame-rot-cap">Last replies'):]
    cap = cap[:cap.index("</div>")]
    assert "first word / total" in cap, "the two times stay"
    assert "openTab('events')" in cap and "ensureModalOpen('/plugins/api_rotation_by_kame/webui/main.html')" in cap
    assert re.search(r">Events\b", cap)


def test_a_rows_status_is_one_short_word_and_the_whole_status_its_tooltip():
    cases = {
        "overloaded earlier · asked again before it is used": "overloaded earlier",
        "overloaded (the provider said so) · asked again in 30 s": "overloaded",
        "slow to start (no first word in time) · skipped for 2 min": "slow to start",
        "2 keys refused - replace them": "2 refused",
        "resting · back in 4 min": "resting",
        "out for today": "out for today",
        "3 of 3 ready": "3 ready",
        "2 of 14 ready": "2 of 14",
    }
    out = run_js("return data.map((t) => V.chipRowWord(t));", list(cases))
    assert out == list(cases.values())
    data = report(lanes=LANES)
    for e in data["view"]["fallback"]["entries"]:
        if e["identity"] == "gemini:main-model":
            e.update(busy_kind="busy", busy_until=NOW - 3, probe_at=NOW - 3, marked=True)
    rows = run_js("return V.chipMenu(data, data.view.generated_at * 1000, 'main').rows;", data)
    assert rows[0]["status"] == "overloaded earlier"
    assert rows[0]["title"] == "overloaded earlier · asked again before it is used"
    assert 'tip($el, m.title)' in MENU


def _halo(activity):
    data = report(activity=activity)
    return run_js("return V.ringModels(data.v).main.map((m) => [m.pool.identity,"
                  " V.ringSvg(m, data.v, data.n * 1000).includes('<animate')]);", {"v": data["view"], "n": NOW})


def test_the_live_ring_is_the_model_really_asked():
    stand_in = {"kind": "calling", "identity": "gemini:main-model", "model": "main-model", "started_at": NOW - 2,
                "phase": "standin", "other": "second", "asking": ["gemini:second"]}
    assert dict(_halo(stand_in)) == {"gemini:main-model": False, "gemini:second": True, "gemini:third": False}
    probe = dict(stand_in, asking=["gemini:second", "gemini:main-model"])
    assert dict(_halo(probe)) == {"gemini:main-model": True, "gemini:second": True, "gemini:third": False}
    waiting = dict(stand_in, kind="waiting", asking=[])
    assert not any(lit for _id, lit in _halo(waiting))
    # an older engine without ``asking``: the model the reply started on, as before
    old = {k: v for k, v in stand_in.items() if k != "asking"}
    assert dict(_halo(old))["gemini:main-model"] is True


def test_the_engine_publishes_the_models_asked_and_the_winner_alone_after_the_win():
    ctx = {"flight": {"job": "chat", "identity": "gemini:main-model", "started": NOW, "context": "c1"}}
    K._kame_flight_asking(ctx, ["gemini:second", "gemini:main-model", "gemini:second", ""])
    assert ctx["flight"]["asking"] == ["gemini:second", "gemini:main-model"]
    K._kame_flight_asking(ctx, ["gemini:second"])
    assert ctx["flight"]["asking"] == ["gemini:second"]
    K._kame_flight_asking(None, ["x"])          # never raises
    K._kame_flight_asking(types.SimpleNamespace(), ["x"])
    src = (ROOT / "kame_engine.py").read_text(encoding="utf-8")
    assert '_kame_flight_asking(ctx, [w.entry])' in src, "the winner alone once it won"
    assert src.count("_kame_flight_asking(ctx, [x.entry for x in legs_open()])") == 2
    assert '"asking": [] if fl.get("waiting") else list(fl.get("asking") or [])' in src


def test_the_cores_overloaded_wait_reads_overloaded_live(clean, monkeypatch):
    """1.9.1.3: a 503 on the lead holds the model busy in the core; the page read "busy earlier" at once (its own busy
    window is set only by a lost race) while Hermes read "overloaded · asked again in ..." from the same core."""
    import time

    import kame_decide as D

    clock = [1000.0]
    ldg = D.Ledger(lambda: clock[0], lambda: time.time())
    monkeypatch.setattr(K, "_kame_ledger_get", lambda: ldg)
    assert K._kame_core_busy_until("g:a") == 0.0
    ldg.refused(D.Refusal(D.MODEL_BUSY, "g:a", "k1", clock[0]), "c", "g")
    until = K._kame_core_busy_until("g:a")
    assert until > time.time(), "the wait is running: its end is in the future"
    assert K._kame_core_busy_until("g:b") == 0.0
    clock[0] += 600.0                                                  # its wait is over: only "marked" stays
    assert K._kame_core_busy_until("g:a") == 0.0 and K._kame_core_marked("g:a") is True
    monkeypatch.setattr(K, "_kame_ledger_get", lambda: None)
    assert K._kame_core_busy_until("g:a") == 0.0
